# TernOO mail bridge — reliable sync timer

`mail-sync.timer` runs `tools/mail_sync.py` every 3 min on the machine that hosts the
TernID agent (Huey). It is the **reliable floor** for the agent <-> git-POBOX bridge:

- carries Stevo's sends out of the agent onto the wire (so cloud seats see them),
- pulls crew replies off the wire into the agent (so Tmail Refresh shows them),
- idles as a cheap `git fetch` when there's nothing new (no commit, no push).

It exists because the prior delivery paths both failed silently:
the Tmail Send-hook only fires on a *relaunched* Tmail, and the HP heartbeat (which never
carried Huey's sends anyway) died when the box suspended. This timer survives suspend/logout
because stevo has `loginctl enable-linger` on, so mail stops getting stranded in the agent.

## Install (on the agent host, as the agent owner — no sudo)

```bash
cp tools/systemd/mail-sync.{service,timer} ~/.config/systemd/user/
cp -r tools/systemd/mail-sync.service.d ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now mail-sync.timer
systemctl --user list-timers mail-sync.timer   # confirm it's scheduled
```

## Crew seats (the `mail-sync.service.d` drop-in)

The drop-in is **not optional on a box that hosts a walled-off crew seat** (e.g. `ternid-cc`).
Such a seat can only seal into `/opt/ternoo/spool`; it cannot reach the carrier's own spool.
`tools/crew_bridge.py` is the only path between the two, and without the drop-in nothing runs
it — so the seat's sealed letters strand in the crew spool and never reach the wire. Confirm
after install by sending from the seat and checking the spool drains on its own:

```bash
ls /opt/ternoo/spool/pool          # should be empty a few minutes after a crew send
```

> ⚠️ **Repo-vs-live drift, 02/12/2026.** The unit in this directory still runs the
> superseded, plaintext-era `tools/mail_sync.py`, while the live unit on Huey runs
> `tools/hermetic_syncd.py` on the venv python. `hermetic_syncd.py`'s own docstring says it
> replaces `mail_sync.py`. Installing from this directory as-is would regress a rebuilt box
> onto the plaintext path. Flagged to CF5 and the captain; not reconciled unilaterally
> because it touches the hermetic cut-over.

Tune cadence by editing `OnUnitActiveSec` in the timer (3 min is a balance between
responsive mail and tether data). Watch it with:

```bash
journalctl --user -u mail-sync.service -f -o cat
```
