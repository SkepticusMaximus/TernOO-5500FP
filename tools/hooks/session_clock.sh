#!/usr/bin/env bash
# session_clock.sh — UserPromptSubmit hook (captain's standing order, 03/12/2026).
# Runs before EVERY prompt reaches the model and prints the real clock plus the gap since the
# previous prompt. Claude Code adds this stdout to the model's context, so the time check no
# longer depends on the agent remembering to do it. If the gap is 2+ hours it orders the
# new-session protocol. Never blocks a prompt: always exits 0.
STATE="${HOME}/.cache/ternoo/session_clock_last"
GAP_NEW_SESSION=$((2 * 3600))
now=$(date +%s)
stamp=$(TZ=Australia/Adelaide date "+%a %d %b %Y %H:%M %Z")
last=$(cat "$STATE" 2>/dev/null)
mkdir -p "$(dirname "$STATE")" 2>/dev/null && printf '%s\n' "$now" > "$STATE" 2>/dev/null

if [[ "$last" =~ ^[0-9]+$ ]]; then
  gap=$((now - last))
  h=$((gap / 3600)); m=$(((gap % 3600) / 60))
  last_h=$(TZ=Australia/Adelaide date -d "@$last" "+%a %d %b %H:%M")
  gap_txt="${h}h ${m}m since the previous prompt (${last_h})"
else
  gap=$GAP_NEW_SESSION
  gap_txt="no previous prompt on record"
fi

echo "CLOCK: ${stamp}. ${gap_txt}."
if (( gap >= GAP_NEW_SESSION )); then
  cat <<'MSG'
NEW SESSION (gap of 2 hours or more). Captain's standing order, CLAUDE.md "Session-start protocol". Before any other work, in THIS reply:
  1. Open the reply with the date and time stamp above, at the TOP.
  2. Mail call: list your inbox (subjects only), open letters addressed to you one at a time.
  3. Reply on the wire to every letter addressed to you.
  4. Check TernDO for items naming you.
  5. One line in the reply on what the mail call found, then the captain's request.
MSG
fi
exit 0
