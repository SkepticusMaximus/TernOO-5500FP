"""manifest.py — the source of truth for the TernOO fleet installer.

Pure data + pure resolution helpers. No side effects, nothing here touches the
filesystem, pip, or systemd — so it is trivially importable and testable. The
installer (install.py) and the self-test (test_install.py) both read from here.

Model
-----
A COMPONENT is one shippable piece of TernOO: a set of repo files, the pip deps
it needs in the venv, the systemd --user units it ships, and the imports that
prove it actually works. Components can depend on other components (``requires``).

A ROLE is the subset of components a given fleet machine gets. A box is brought
"up to spec" for its role by installing exactly that subset — no more.

Everything here is keyed by short stable names so roles compose by reference.

Dependency facts were read straight out of the tree (import scans), not guessed:
  * hermetic mail chain (keyholder/hermetic_*) -> pyrage + cryptography
  * Tmail / TernDO (FlowCode/*_qt.py)           -> PySide6
  * FlowCode IDE (flowcode_dpg.py)              -> dearpygui
  * p2pcp mesh node (5500fp/p2pcp_*.py)         -> pure stdlib (ARM-friendly)
  * mail bridge (mail_sync.py)                  -> pure stdlib (runs on system python3)
  * ternid-agent                                -> a Rust binary (cargo), NOT a pip dep
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Unit:
    """A systemd --user unit this component ships.

    ``src`` is the unit file's path relative to the repo root; ``name`` is the
    filename it is installed as under ~/.config/systemd/user/. ``enable`` means
    the role turns it on (`enable --now`); False units are laid down but left
    inert (e.g. successor units parked until a cut-over, or opt-in services).
    """

    src: str
    name: str
    enable: bool = False


@dataclass(frozen=True)
class PipDep:
    """A venv dependency. ``pkg`` is the pip name, ``module`` the import name used
    to verify the install actually took (they differ often enough to keep both)."""

    pkg: str
    module: str


@dataclass(frozen=True)
class Component:
    key: str
    summary: str
    pip: List[PipDep] = field(default_factory=list)
    requires: List[str] = field(default_factory=list)
    files: List[str] = field(default_factory=list)   # repo-relative, must exist
    units: List[Unit] = field(default_factory=list)
    needs_display: bool = False                       # GUI; skip import-probe headless
    notes: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class Role:
    key: str
    summary: str
    components: List[str]           # component keys (requires are expanded later)


# --------------------------------------------------------------------------- #
# Components — inferred from the repo
# --------------------------------------------------------------------------- #
_MAIL = PipDep("pyrage", "pyrage")
_CRYPTO = PipDep("cryptography", "cryptography")
_QT = PipDep("PySide6", "PySide6")
_DPG = PipDep("dearpygui", "dearpygui")

COMPONENTS: Dict[str, Component] = {
    "mail": Component(
        key="mail",
        summary="Hermetic end-to-end mail chain (CLI): seal/open, send (hsend), read (hread).",
        pip=[_MAIL, _CRYPTO],
        files=[
            "tools/hsend.py",
            "tools/hread.py",
            "tools/hermetic_mailbox.py",
            "tools/keyholder.py",
            "tools/hermetic_store.py",
            "tools/hermetic_wire.py",
            "tools/ternid_pins.py",
        ],
        notes=[
            "pyrage = age sealing; cryptography = the Ed25519/X25519 keys keyholder.py uses. Both required.",
        ],
    ),
    "ternid-agent": Component(
        key="ternid-agent",
        summary="TernID agent — the sealed per-seat mail store (Rust) Tmail and the bridge talk to over a unix socket.",
        pip=[],  # a cargo-built binary, not a pip dep
        units=[Unit("tools/systemd/ternid-agent.service", "ternid-agent.service", enable=True)],
        notes=[
            "Binary built out of the separate TernID repo: `cargo build` -> TernID/target/debug/ternid-agent.",
            "The unit expects /run/ternid (2750 stevo:ternid), created at boot by /etc/tmpfiles.d/ternid.conf.",
            "That tmpfiles drop + the ternid group are the one root-level step; everything else is user-level.",
        ],
    ),
    "mail-bridge": Component(
        key="mail-bridge",
        summary="Reliable mail-sync floor: carries sends onto the wire and pulls crew replies back, every 3 min.",
        pip=[],  # mail_sync.py is pure stdlib and the unit runs it on system python3
        requires=["mail", "ternid-agent"],
        files=["tools/mail_sync.py"],
        units=[
            Unit("tools/systemd/mail-sync.service", "mail-sync.service", enable=False),
            Unit("tools/systemd/mail-sync.timer", "mail-sync.timer", enable=True),
        ],
        notes=[
            "Needs `loginctl enable-linger` so the --user timer survives logout/suspend.",
        ],
    ),
    "mail-carrier": Component(
        key="mail-carrier",
        summary="Hermetic wire carrier — moves SEALED envelopes between the spool and the private Tmail wire.",
        pip=[_MAIL, _CRYPTO],
        requires=["mail"],
        files=["tools/hermetic_syncd.py"],
        units=[
            Unit("tools/systemd/hermetic-wire-sync.service", "hermetic-wire-sync.service", enable=False),
            Unit("tools/systemd/hermetic-wire-sync.timer", "hermetic-wire-sync.timer", enable=False),
        ],
        notes=[
            "Successor to the plaintext mail-bridge; laid down but deliberately NOT enabled until the key ceremony / cut-over.",
        ],
    ),
    "tmail": Component(
        key="tmail",
        summary="Tmail — the Qt mailbox GUI (reads the TernID agent).",
        pip=[_QT],
        requires=["mail"],
        files=["FlowCode/mailbox_qt.py"],
        needs_display=True,
    ),
    "terndo": Component(
        key="terndo",
        summary="TernDO — the Qt objective-tracker / to-do GUI.",
        pip=[_QT],
        files=["FlowCode/terndo_qt.py"],
        needs_display=True,
    ),
    "flowcode": Component(
        key="flowcode",
        summary="FlowCode — the visual programming IDE (DearPyGui).",
        pip=[_DPG],
        files=["FlowCode/flowcode_dpg.py"],
        needs_display=True,
    ),
    "p2pcp": Component(
        key="p2pcp",
        summary="P2PCP mesh node — pure-stdlib compute marketplace worker (ARM-friendly: no wheels to build).",
        pip=[],  # pure stdlib by design
        files=[
            "5500fp/p2pcp_node.py",
            "5500fp/p2pcp_service.py",
            "5500fp/p2pcp_daemon.py",
            "5500fp/p2pcp_wire.py",
            "5500fp/p2pcp_ledger.py",
            "5500fp/p2pcp_socket.py",
            "5500fp/p2pcp_worker.py",
        ],
        units=[
            # Opt-in per box: an operator chooses which market(s) to run.
            Unit("tools/p2pvp-earn.service", "p2pvp-earn.service", enable=False),
            Unit("tools/p2pvp-ghost.service", "p2pvp-ghost.service", enable=False),
        ],
        notes=[
            "The p2pvp units run on /usr/bin/python3 — fine, since p2pcp is pure stdlib.",
            "Enable earn/ghost per box once a keyfile exists under ~/.p2pcp/.",
        ],
    ),
}


# --------------------------------------------------------------------------- #
# Roles — the per-machine subsets
# --------------------------------------------------------------------------- #
ROLES: Dict[str, Role] = {
    "workstation": Role(
        key="workstation",
        summary="Huey / Lenny — full personal workstation: Tmail + TernDO + FlowCode, on the mail backend.",
        components=["ternid-agent", "mail", "mail-bridge", "tmail", "terndo", "flowcode"],
    ),
    "clean-install-testbed": Role(
        key="clean-install-testbed",
        summary="The 'junkyard dog' Lenovo — minimal headless proof a fresh box comes up: venv + the mail chain, no GUI, no services.",
        components=["mail"],
    ),
    "node": Role(
        key="node",
        summary="The Pi — public-facing always-on mesh node (ARM): p2pcp worker on the mail agent.",
        components=["ternid-agent", "mail", "p2pcp"],
    ),
    "compute": Role(
        key="compute",
        summary="Lenny — compute worker (often offline, NOT public): a p2pcp mesh node with its own "
                "identity on the mail agent; the fleet's heavy-lifter, same stack as a node minus the "
                "public-facing posture.",
        components=["ternid-agent", "mail", "p2pcp"],
    ),
    # TODO(backup/Dell): a 'backup' role for the Dell is deliberately NOT guessed here — the Dell is
    # unaudited, so its restore-target component set is a captain's call, not an inference.
}


# --------------------------------------------------------------------------- #
# Resolution helpers (pure)
# --------------------------------------------------------------------------- #
def resolve_components(role_key: str) -> List[str]:
    """Return the role's component keys with ``requires`` expanded transitively,
    in a stable install order (dependencies first), each appearing once."""
    if role_key not in ROLES:
        raise KeyError(f"unknown role: {role_key!r} (known: {', '.join(sorted(ROLES))})")

    ordered: List[str] = []
    seen: set = set()

    def visit(key: str, stack: tuple = ()):
        if key in seen:
            return
        if key in stack:
            raise ValueError(f"circular component dependency: {' -> '.join(stack + (key,))}")
        if key not in COMPONENTS:
            raise KeyError(f"role {role_key!r} references unknown component {key!r}")
        for dep in COMPONENTS[key].requires:
            visit(dep, stack + (key,))
        seen.add(key)
        ordered.append(key)

    for c in ROLES[role_key].components:
        visit(c)
    return ordered


def pip_deps(role_key: str) -> List[PipDep]:
    """De-duplicated pip deps for a role, preserving first-seen order."""
    out: List[PipDep] = []
    seen: set = set()
    for ckey in resolve_components(role_key):
        for dep in COMPONENTS[ckey].pip:
            if dep.pkg not in seen:
                seen.add(dep.pkg)
                out.append(dep)
    return out


def import_checks(role_key: str) -> List[str]:
    """Module names to probe in the venv to verify the role installed."""
    out: List[str] = []
    seen: set = set()
    for dep in pip_deps(role_key):
        if dep.module not in seen:
            seen.add(dep.module)
            out.append(dep.module)
    return out


def component_files(role_key: str) -> List[str]:
    """All repo-relative files the role's components ship (deduped, ordered)."""
    out: List[str] = []
    seen: set = set()
    for ckey in resolve_components(role_key):
        for f in COMPONENTS[ckey].files:
            if f not in seen:
                seen.add(f)
                out.append(f)
    return out


def units(role_key: str) -> List[Unit]:
    """All systemd --user units the role's components ship (deduped by name)."""
    out: List[Unit] = []
    seen: set = set()
    for ckey in resolve_components(role_key):
        for u in COMPONENTS[ckey].units:
            if u.name not in seen:
                seen.add(u.name)
                out.append(u)
    return out


def units_to_enable(role_key: str) -> List[Unit]:
    return [u for u in units(role_key) if u.enable]


def needs_display(role_key: str) -> bool:
    return any(COMPONENTS[c].needs_display for c in resolve_components(role_key))
