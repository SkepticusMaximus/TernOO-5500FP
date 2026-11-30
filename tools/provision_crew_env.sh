#!/usr/bin/env bash
# Stand up CC's crew environment at /opt/ternoo — the shared, crew-group area a walled-off agent
# seat (ternid-cc) can actually reach: the mail tools, a venv with pyrage, and a drop-box it seals
# into. Keeps CC TOKEN-FREE: ternid-cc never does git. It seals into /opt/ternoo/spool with its own
# key; the existing carrier (which already holds the wire credential, as stevo) drains the drop-box
# and mirrors incoming back. CC's key stays private in ~ternid-cc; only sealed bytes cross here.
#
# REVIEW, then run with sudo. Needs connectivity for the one-time pyrage install (a few MB).
#   sudo bash tools/provision_crew_env.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo: sudo bash $0"; exit 1; }

BASE=/opt/ternoo
REPO_SRC=/home/stevo/dev/SkepticusMaximus/TernOO-5500FP
CAPTAIN="${SUDO_USER:-stevo}"

getent group crew >/dev/null || groupadd crew
id ternid-cc >/dev/null 2>&1 || { echo "run provision_ternid_cc.sh first"; exit 1; }
# both the carrier (captain's user) and the agent seat must share the crew drop-box
usermod -aG crew "$CAPTAIN"
usermod -aG crew ternid-cc

# W2 (CF5 re-gate): the CODE dirs are root-owned and NOT crew-writable — the code
# CC's key runs must change only by a root install. Only the DROP-BOXES (spool/,
# inbox/) are crew-writable + setgid, and they hold sealed envelopes + public cards,
# never code.
install -d -m 0755 "$BASE" "$BASE/tools"
install -d -m 2775 -g crew "$BASE/spool" "$BASE/spool/pool" "$BASE/spool/directory" \
                           "$BASE/inbox" "$BASE/inbox/pool" "$BASE/inbox/directory"

# 1. the mail tools — a LOCAL copy (no internet; ternid-cc runs hsend from here).
#    Root-owned, world-readable, NOT group-writable (W2): tools change by root only.
cp -a "$REPO_SRC/tools/"*.py "$BASE/tools/"
chown -R root:root "$BASE/tools"
find "$BASE/tools" -type d -exec chmod 0755 {} +
find "$BASE/tools" -type d -exec chmod g-s {} +      # GNU numeric mode keeps dir setgid; strip it
find "$BASE/tools" -type f -exec chmod 0644 {} +

# 2. a venv with the mail-chain deps (the only networked step). pyrage = age sealing;
#    cryptography = the Ed25519/X25519 keys keyholder.py uses. BOTH are required.
if [ ! -x "$BASE/venv/bin/python" ]; then
    python3 -m venv "$BASE/venv"
fi
"$BASE/venv/bin/pip" install --quiet pyrage cryptography || {
    echo "!! dep install failed (offline?). Re-run this script when you have connectivity." >&2
    exit 2; }
# root-owned, world read/exec, NOT group-writable (W2): the venv CC runs changes by root only.
chown -R root:root "$BASE/venv"
find "$BASE/venv" -type d -exec chmod 0755 {} +
find "$BASE/venv" -type d -exec chmod g-s {} +       # GNU numeric mode keeps dir setgid; strip it
find "$BASE/venv" -type f -exec chmod go-w {} +

echo "OK — /opt/ternoo up:"
echo "   tools/            (mail code — root-owned, world-read; W2: NOT crew-writable)"
echo "   venv/             (python + deps — root-owned, world read/exec; W2: NOT crew-writable)"
echo "   spool/{pool,directory}   outgoing — ternid-cc seals here, carrier drains it (crew-writable)"
echo "   inbox/{pool,directory}   incoming — carrier mirrors here for ternid-cc to open (crew-writable)"
echo "Code (tools/, venv/) is root-owned and read-only to crew; only the sealed-envelope"
echo "drop-boxes (spool/, inbox/) are crew-writable + setgid. You and ternid-cc are both in crew."
echo "NOTE: group membership applies to NEW logins — I'll account for that in the wrapper."
echo "Next: I wire the carrier to drain spool/ + mirror inbox/, adapt hsend to this env, then you mint CC's key."
