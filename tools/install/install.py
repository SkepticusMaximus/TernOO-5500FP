#!/usr/bin/env python3
"""install.py — the TernOO fleet, user-level installer.

Given ``--role NAME``, bring a box up to spec for that role and nothing more:

  1. create/reuse a per-machine venv (system python is PEP-668 locked),
  2. pip-install only the deps that role's components need,
  3. verify the role's files are present in the repo (laid down in-place),
  4. wire the role's systemd --user units (copy -> daemon-reload -> enable),
     and turn on `loginctl enable-linger` so --user timers survive logout,
  5. verify: the deps import in the venv and the units are registered.

Design rules this honours:
  * --dry-run is the DEFAULT. You must pass --apply to change anything.
  * Idempotent: re-running brings a box back up to spec, never doubles up.
  * Offline-tolerant: if pip can't reach the net, say so clearly and stop —
    don't half-install and don't crash with a stack trace.
  * User-level: no root. The only root step (ternid tmpfiles + group) is
    flagged in notes, never performed here.

Run it from anywhere; the repo root is found relative to this file (override
with --repo). The venv defaults to ~/.venvs/ternoo (override with --venv).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

# Import the manifest whether run as a module or a loose script.
try:
    from . import manifest as M
except ImportError:  # pragma: no cover - direct `python install.py` invocation
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import manifest as M  # type: ignore


# --------------------------------------------------------------------------- #
# Plan — a pure, inspectable description of what an apply WOULD do.
# --------------------------------------------------------------------------- #
@dataclass
class FileItem:
    rel: str
    abs: Path
    exists: bool


@dataclass
class UnitItem:
    name: str
    src: Path
    src_exists: bool
    dest: Path
    enable: bool


@dataclass
class Plan:
    role: str
    role_summary: str
    repo_root: Path
    venv_dir: Path
    venv_python: Path
    systemd_user_dir: Path
    components: List[str]
    pip_pkgs: List[str]
    import_modules: List[str]
    files: List[FileItem]
    units: List[UnitItem]
    needs_display: bool
    notes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def enable_unit_names(self) -> List[str]:
        return [u.name for u in self.units if u.enable]

    @property
    def missing_files(self) -> List[str]:
        return [f.rel for f in self.files if not f.exists]

    @property
    def missing_units(self) -> List[str]:
        return [u.name for u in self.units if not u.src_exists]


# --------------------------------------------------------------------------- #
# Path discovery
# --------------------------------------------------------------------------- #
def default_repo_root() -> Path:
    # tools/install/install.py -> repo root is two parents up.
    return Path(__file__).resolve().parents[2]


def default_venv_dir() -> Path:
    return Path(os.path.expanduser("~/.venvs/ternoo"))


def systemd_user_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return Path(base) / "systemd" / "user"


def venv_python(venv_dir: Path) -> Path:
    return venv_dir / "bin" / "python"


# --------------------------------------------------------------------------- #
# Plan building (pure — no side effects)
# --------------------------------------------------------------------------- #
def build_plan(role: str, repo_root: Path, venv_dir: Path) -> Plan:
    repo_root = Path(repo_root).resolve()
    venv_dir = Path(venv_dir).expanduser()

    components = M.resolve_components(role)
    pip_pkgs = [d.pkg for d in M.pip_deps(role)]
    import_modules = M.import_checks(role)
    sysd = systemd_user_dir()

    files = [
        FileItem(rel=f, abs=repo_root / f, exists=(repo_root / f).is_file())
        for f in M.component_files(role)
    ]
    units = [
        UnitItem(
            name=u.name,
            src=repo_root / u.src,
            src_exists=(repo_root / u.src).is_file(),
            dest=sysd / u.name,
            enable=u.enable,
        )
        for u in M.units(role)
    ]

    notes: List[str] = []
    for ckey in components:
        for n in M.COMPONENTS[ckey].notes:
            notes.append(f"[{ckey}] {n}")

    warnings: List[str] = []
    for f in files:
        if not f.exists:
            warnings.append(f"missing repo file: {f.rel}")
    for u in units:
        if not u.src_exists:
            warnings.append(f"missing unit source: {u.src}")
    disp = M.needs_display(role)
    if disp:
        warnings.append(
            "role includes GUI components; import-probe of GUI deps is skipped when no display is detected."
        )

    return Plan(
        role=role,
        role_summary=M.ROLES[role].summary,
        repo_root=repo_root,
        venv_dir=venv_dir,
        venv_python=venv_python(venv_dir),
        systemd_user_dir=sysd,
        components=components,
        pip_pkgs=pip_pkgs,
        import_modules=import_modules,
        files=files,
        units=units,
        needs_display=disp,
        notes=notes,
        warnings=warnings,
    )


# --------------------------------------------------------------------------- #
# Printing
# --------------------------------------------------------------------------- #
def print_plan(plan: Plan, dry_run: bool) -> None:
    head = "DRY-RUN plan (no changes will be made)" if dry_run else "APPLY plan"
    print(f"=== TernOO installer — {head} ===")
    print(f"role      : {plan.role} — {plan.role_summary}")
    print(f"repo      : {plan.repo_root}")
    print(f"venv      : {plan.venv_dir}")
    print(f"systemd   : {plan.systemd_user_dir}")
    print(f"components: {', '.join(plan.components)}")
    print()

    print("1. venv")
    if plan.venv_dir.exists():
        print(f"   reuse existing venv at {plan.venv_dir}")
    else:
        print(f"   create venv: python3 -m venv {plan.venv_dir}")

    print("2. pip deps (into the venv)")
    if plan.pip_pkgs:
        for p in plan.pip_pkgs:
            print(f"   - {p}")
    else:
        print("   (none — this role is pure stdlib)")

    print("3. component files (sourced in-place from the repo)")
    for f in plan.files:
        mark = "ok" if f.exists else "MISSING"
        print(f"   [{mark}] {f.rel}")
    if not plan.files:
        print("   (none)")

    print("4. systemd --user units")
    if plan.units:
        for u in plan.units:
            mark = "ok" if u.src_exists else "MISSING"
            act = "enable --now" if u.enable else "install only (inert)"
            print(f"   [{mark}] {u.name:<28} -> {act}")
        if any(u.enable for u in plan.units):
            print("   + loginctl enable-linger (so --user timers survive logout/suspend)")
    else:
        print("   (none)")

    print("5. verify")
    if plan.import_modules:
        print(f"   import probe in venv: {', '.join(plan.import_modules)}")
    else:
        print("   import probe: (none — pure stdlib)")
    if plan.enable_unit_names:
        print(f"   unit check: {', '.join(plan.enable_unit_names)} active/enabled")

    if plan.notes:
        print("\nnotes:")
        for n in plan.notes:
            print(f"   - {n}")
    if plan.warnings:
        print("\nwarnings:")
        for w in plan.warnings:
            print(f"   ! {w}")

    if dry_run:
        print("\nDry run only. Re-run with --apply to perform these steps.")


# --------------------------------------------------------------------------- #
# Apply steps (side-effecting; never reached in dry-run)
# --------------------------------------------------------------------------- #
class StepError(Exception):
    """A step failed in a way that should stop the apply with a clear message."""


def _run(cmd: List[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ensure_venv(plan: Plan) -> None:
    py = plan.venv_python
    if py.exists():
        print(f"   venv present: {plan.venv_dir}")
        return
    print(f"   creating venv: {plan.venv_dir}")
    r = _run([sys.executable, "-m", "venv", str(plan.venv_dir)])
    if r.returncode != 0 or not py.exists():
        hint = ""
        if "ensurepip" in (r.stderr or "") or "venv" in (r.stderr or "").lower():
            hint = " (is python3-venv installed? `sudo apt install python3-venv`)"
        raise StepError(f"venv creation failed{hint}:\n{(r.stderr or r.stdout).strip()}")


def _looks_offline(text: str) -> bool:
    t = (text or "").lower()
    needles = (
        "temporary failure in name resolution",
        "failed to establish a new connection",
        "network is unreachable",
        "could not find a version",   # often a side effect of no index reachable
        "connection timed out",
        "no route to host",
        "max retries exceeded",
        "getaddrinfo failed",
    )
    return any(n in t for n in needles)


def pip_install(plan: Plan) -> None:
    if not plan.pip_pkgs:
        print("   no pip deps for this role (pure stdlib)")
        return
    py = plan.venv_python
    # Upgrade pip quietly is nice-to-have but optional; skip to stay fast/offline-safe.
    cmd = [str(py), "-m", "pip", "install", "--disable-pip-version-check", *plan.pip_pkgs]
    print(f"   pip install {' '.join(plan.pip_pkgs)}")
    r = _run(cmd)
    if r.returncode != 0:
        if _looks_offline(r.stderr) or _looks_offline(r.stdout):
            raise StepError(
                "pip could not reach the network. The deps are NOT installed.\n"
                "   Connect to the net (or point at a local wheelhouse) and re-run with --apply.\n"
                f"   packages still needed: {', '.join(plan.pip_pkgs)}"
            )
        raise StepError(f"pip install failed:\n{(r.stderr or r.stdout).strip()}")


def lay_down_files(plan: Plan) -> None:
    # Files are sourced in-place from the repo; we only verify presence here.
    missing = plan.missing_files
    if missing:
        raise StepError("component files missing from the repo: " + ", ".join(missing))
    print(f"   {len(plan.files)} component file(s) present")


def wire_units(plan: Plan) -> None:
    if not plan.units:
        print("   no units for this role")
        return
    missing = plan.missing_units
    if missing:
        raise StepError("unit source files missing: " + ", ".join(missing))

    plan.systemd_user_dir.mkdir(parents=True, exist_ok=True)
    for u in plan.units:
        shutil.copyfile(u.src, u.dest)
        print(f"   installed {u.name}")

    systemctl = shutil.which("systemctl")
    if not systemctl:
        print("   ! systemctl not found — units copied but not loaded (no systemd user session?)")
        return

    _run([systemctl, "--user", "daemon-reload"])

    if any(u.enable for u in plan.units):
        loginctl = shutil.which("loginctl")
        if loginctl:
            _run([loginctl, "enable-linger", os.environ.get("USER", "")])
            print("   loginctl enable-linger set")
        for u in plan.units:
            if u.enable:
                r = _run([systemctl, "--user", "enable", "--now", u.name])
                status = "enabled+started" if r.returncode == 0 else f"enable FAILED ({r.stderr.strip()})"
                print(f"   {u.name}: {status}")


def verify(plan: Plan) -> List[str]:
    problems: List[str] = []
    py = plan.venv_python

    # import probe — skip GUI modules when headless (they import fine but may need a display at runtime)
    headless = not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY")
    gui_modules = {"PySide6", "dearpygui"}
    for mod in plan.import_modules:
        if headless and mod in gui_modules:
            print(f"   skip import {mod} (headless; GUI dep)")
            continue
        r = _run([str(py), "-c", f"import {mod}"])
        if r.returncode == 0:
            print(f"   import ok: {mod}")
        else:
            problems.append(f"import failed: {mod}")
            print(f"   import FAILED: {mod}: {r.stderr.strip()}")

    # unit check
    systemctl = shutil.which("systemctl")
    if systemctl and plan.enable_unit_names:
        r = _run([systemctl, "--user", "list-unit-files", "--no-legend"])
        present = r.stdout
        for name in plan.enable_unit_names:
            if name in present:
                print(f"   unit registered: {name}")
            else:
                problems.append(f"unit not registered: {name}")
                print(f"   unit MISSING: {name}")
    return problems


def apply(plan: Plan) -> int:
    print("=== applying ===")
    try:
        print("1. venv");            ensure_venv(plan)
        print("2. pip deps");        pip_install(plan)
        print("3. component files"); lay_down_files(plan)
        print("4. systemd units");   wire_units(plan)
        print("5. verify")
        problems = verify(plan)
    except StepError as e:
        print(f"\nSTOPPED: {e}", file=sys.stderr)
        return 2
    if problems:
        print("\nFinished WITH PROBLEMS:")
        for p in problems:
            print(f"   ! {p}")
        return 1
    print(f"\nOK — box is up to spec for role '{plan.role}'.")
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="install.py",
        description="TernOO fleet user-level installer. --dry-run is the default; pass --apply to change the box.",
    )
    ap.add_argument("--role", help="role to install: " + ", ".join(sorted(M.ROLES)))
    ap.add_argument("--list-roles", action="store_true", help="list roles and their components, then exit")
    ap.add_argument("--repo", default=None, help="repo root (default: inferred from this file)")
    ap.add_argument("--venv", default=None, help="venv dir (default: ~/.venvs/ternoo)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="dry_run", action="store_true", help="print the plan, change nothing (DEFAULT)")
    mode.add_argument("--apply", dest="dry_run", action="store_false", help="actually perform the install")
    ap.set_defaults(dry_run=True)  # safety: dry-run unless --apply is given
    return ap


def list_roles() -> None:
    print("TernOO fleet roles:\n")
    for key in sorted(M.ROLES):
        role = M.ROLES[key]
        comps = M.resolve_components(key)
        pips = [d.pkg for d in M.pip_deps(key)] or ["(stdlib only)"]
        print(f"  {key}")
        print(f"     {role.summary}")
        print(f"     components: {', '.join(comps)}")
        print(f"     pip deps  : {', '.join(pips)}")
        print()


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)

    if args.list_roles:
        list_roles()
        return 0

    if not args.role:
        print("error: --role is required (or use --list-roles)", file=sys.stderr)
        list_roles()
        return 2

    if args.role not in M.ROLES:
        print(f"error: unknown role {args.role!r}. Known roles: {', '.join(sorted(M.ROLES))}", file=sys.stderr)
        return 2

    repo_root = Path(args.repo).resolve() if args.repo else default_repo_root()
    venv_dir = Path(args.venv).expanduser() if args.venv else default_venv_dir()

    plan = build_plan(args.role, repo_root, venv_dir)
    print_plan(plan, dry_run=args.dry_run)

    if args.dry_run:
        return 0
    print()
    return apply(plan)


if __name__ == "__main__":
    raise SystemExit(main())
