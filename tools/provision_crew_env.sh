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

# setgid dirs so everything new lands in the crew group automatically
install -d -m 2775 -g crew "$BASE" "$BASE/tools" \
                           "$BASE/spool/pool" "$BASE/spool/directory" \
                           "$BASE/inbox/pool" "$BASE/inbox/directory"

# 1. the mail tools — a LOCAL copy (no internet; ternid-cc runs hsend from here)
cp -a "$REPO_SRC/tools/"*.py "$BASE/tools/"
chgrp -R crew "$BASE/tools"; chmod -R g+rwX "$BASE/tools"

# 2. a venv with the mail-chain deps (the only networked step). pyrage = age sealing;
#    cryptography = the Ed25519/X25519 keys keyholder.py uses. BOTH are required.
if [ ! -x "$BASE/venv/bin/python" ]; then
    python3 -m venv "$BASE/venv"
fi
"$BASE/venv/bin/pip" install --quiet pyrage cryptography || {
    echo "!! dep install failed (offline?). Re-run this script when you have connectivity." >&2
    exit 2; }
chgrp -R crew "$BASE/venv"; chmod -R g+rwX "$BASE/venv"

echo "OK — /opt/ternoo up:"
echo "   tools/            (mail code, crew-readable)"
echo "   venv/             (python + pyrage, crew-readable)"
echo "   spool/{pool,directory}   outgoing — ternid-cc seals here, carrier drains it"
echo "   inbox/{pool,directory}   incoming — carrier mirrors here for ternid-cc to open"
echo "All group 'crew', setgid. Your user and ternid-cc are both in crew."
echo "NOTE: group membership applies to NEW logins — I'll account for that in the wrapper."
echo "Next: I wire the carrier to drain spool/ + mirror inbox/, adapt hsend to this env, then you mint CC's key."
