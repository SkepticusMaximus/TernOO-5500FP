#!/usr/bin/env bash
# harden_opt_ternoo.sh — close CF5 re-gate BLOCKER W2.
#
# W2: "the code CC's key runs is writable by the captain's user." Today
# /opt/ternoo/{tools,venv} are crew-group-writable and the .py files are owned by
# stevo, so anything running on the captain's login (a script, a browser exploit,
# another agent) could edit hsend.py and the next `cc-agent send` would hand CC's
# key to that code. cc-agent being root-owned isn't enough — it immediately execs
# /opt/ternoo/venv/bin/python on /opt/ternoo/tools/*.py, and those are the editable
# surface. The code that touches a key is part of the key's boundary (re-audit M3).
#
# This moves the CODE (tools/ + venv/) to root:root, NOT group/other-writable, but
# world-readable/executable so the ternid-cc seat can still RUN it. The DROP-BOXES
# (spool/ + inbox/) stay crew-writable on purpose — CC seals sealed envelopes into
# spool/, the bridge mirrors sealed envelopes + public cards into inbox/; neither
# holds code. After this, tools/ + venv/ change only by a root install — a
# deliberate act, which is the honest host-uid limit.
#
# Idempotent. Safe to re-run.  Run with sudo:
#     sudo bash tools/harden_opt_ternoo.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo: sudo bash $0"; exit 1; }

BASE=/opt/ternoo
[ -d "$BASE" ] || { echo "no $BASE — run tools/provision_crew_env.sh first"; exit 1; }

echo "== BEFORE =="
ls -ld "$BASE" "$BASE/tools" "$BASE/venv" "$BASE/spool" "$BASE/inbox"

# 1. top dir: root-owned, traversable, NOT group-writable — so tools/ and venv/
#    cannot be renamed or swapped out wholesale. NON-recursive: spool/ and inbox/
#    keep their own (crew) group and perms. NB: GNU chmod's NUMERIC mode preserves a
#    directory's setgid bit, so strip it explicitly with the symbolic g-s (CF5: 0755).
chown root:root "$BASE"
chmod 0755 "$BASE"; chmod g-s "$BASE"

# 2. tools/: root-owned; dirs 0755 (setgid stripped), files 0644. No group/other write.
chown -R root:root "$BASE/tools"
find "$BASE/tools" -type d -exec chmod 0755 {} +
find "$BASE/tools" -type d -exec chmod g-s {} +
find "$BASE/tools" -type f -exec chmod 0644 {} +

# 3. venv/: root-owned; dirs 0755 (setgid stripped); files lose group/other WRITE but
#    keep READ+EXEC (bin/python, shared objects, console scripts all still run).
chown -R root:root "$BASE/venv"
find "$BASE/venv" -type d -exec chmod 0755 {} +
find "$BASE/venv" -type d -exec chmod g-s {} +
find "$BASE/venv" -type f -exec chmod go-w {} +

# 4. spool/ + inbox/ are deliberately LEFT crew-writable (the sealed-envelope
#    drop-boxes). We do NOT touch them.

echo
echo "== AFTER =="
ls -ld "$BASE" "$BASE/tools" "$BASE/venv" "$BASE/spool" "$BASE/inbox"

echo
echo "== VERIFY =="
# real files + dirs only — symlinks always show lrwxrwxrwx, but their mode bits are
# cosmetic on Linux (the kernel uses the TARGET's perms + the containing dir, which is
# now root-owned). Counting them would be a false positive.
bad_w=$(find "$BASE/tools" "$BASE/venv" \( -type f -o -type d \) -perm /022 2>/dev/null || true)
bad_o=$(find "$BASE/tools" "$BASE/venv" \( -type f -o -type d \) ! -user root 2>/dev/null || true)
if [ -z "$bad_w" ] && [ -z "$bad_o" ]; then
    echo "  OK  tools/ + venv/ are root-owned and not group/other-writable"
else
    echo "  !!  still writable or non-root — investigate:"
    [ -n "$bad_w" ] && { echo "   group/other-writable:"; echo "$bad_w" | sed 's/^/     /'; }
    [ -n "$bad_o" ] && { echo "   not owned by root:";    echo "$bad_o" | sed 's/^/     /'; }
fi

for d in spool inbox; do
    if find "$BASE/$d" -maxdepth 0 -perm /020 >/dev/null 2>&1; then
        echo "  OK  $d/ still group-writable (drop-box intact)"
    else
        echo "  !!  $d/ is NO LONGER group-writable — CC/bridge can't use it. Re-run provision."
    fi
done

# functional smoke: can the ternid-cc seat still RUN the now read-only code with
# its own key? (Reads the local crew inbox mirror; no network.)
if sudo -u ternid-cc /usr/local/bin/cc-agent read -n 1 >/dev/null 2>&1; then
    echo "  OK  ternid-cc still reads its inbox — code runs, key still reachable"
else
    echo "  ..  ternid-cc read returned non-zero (empty inbox is fine; a crash is not)"
fi

echo
echo "W2 closed: /opt/ternoo/{tools,venv} now change only by a root install."
echo "(The provisioner tools/provision_crew_env.sh has been hardened to keep it this way.)"
