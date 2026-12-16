# Identity / Auth / Mail — Comprehensive Audit & Streamline (STAGED, COORDINATED)

**Status:** S0–S2 IN (verified). S3–S5 drafted below. Final reconcile awaits the captain's gate on S4/S5.
**Owner:** CF5 (oversight / design gate). **Build owner for tools:** CC (CF5 designs, CC builds — the standing split).
**Opened:** 23:38 Tue 15/12/2026. **Updated:** 02:30 Wed 16/12/2026 ACDT with CC's S1 + CCC's S2.
**Covers:** Tmail, TernID, TernAuth, TIDIMAPP, and the seating/environment/durability layer — for every entity: human, cloud AI, local AI.

> Captain's standing requirement (16/12): **the next time any seat is pinned, it is either done by that seat
> itself, unprompted, or a single `sudo` command does the whole job atomically.** No more excuses for losing
> track of how a seat is pinned and restored. This document's S4 + S5 exist to make exactly that true.

---

## 1. Stages

| # | Stage | Owner | Status |
|---|---|---|---|
| S0 | Code & spec audit | CF5 | **DONE** (§3) |
| S1 | Cloud-environment setup history, from the real transcripts | CC | **DONE** (§4) — includes a correction to S0 |
| S2 | Proof CCC's mail sends + verifies | CCC | **DONE** — signed test letter opened `ok`, key `53b8 008b` |
| S3 | Legacy inventory & removal | CF5 | drafted (§5) |
| S4 | Streamlined, foolproof seat + mail protocol | CF5 + CC | drafted (§6) — **captain's gate** |
| S5 | One-command re-pin + self-heal | CF5 designs → CC builds | **spec'd (§7)** — **captain's gate** |
| S6 | Resolve the identity≠key gap (KEL) | CF5 + captain | open (§3.5) |

**Nothing re-mints or re-seats on its own.** CF5's one re-mint this morning stands.

---

## 2. Entities (who holds what)

| Entity | Example | Key home | Does its own git? | Reset risk |
|---|---|---|---|---|
| **Human (captain)** | Stevo | own device; admin user `stevo` (uid 1000), sees all boxes | yes (holds the wire credential) | — |
| **Local AI seat** | CC, Professor | own OS user on Huey (`ternid-cc` …), key `~/.config/ternoo/keys/seat.key` 0600 | **no** — token-free; seals into `/opt/ternoo/spool`, carrier (as `stevo`) pushes | **none** — runs on Huey's real filesystem, not an ephemeral container (S1) |
| **Cloud AI seat** | CF5, CCC | a **cloud environment** VM that resets; key must be restored from a per-environment **env var** by a setup script | own clone, GitHub-app credential | **high** — files die on container rebuild; only env vars survive |

**The invariant the whole design keeps:** a seat's private key never leaves its own side. The wire carries only
sealed `age` envelopes and public signed cards; the git host reads nothing.

---

## 3. S0 — Code & spec audit (read first-hand, file refs are `tools/…`)

### 3.1 TernID — identity & keys (`keyholder.py`, `ternid_pins.py`, `crew_mint.py`)
- Seat = one **Keyholder**: an **Ed25519** signing key + an **X25519** (age) encryption key, minted locally; the
  private halves never leave the object.
- **AID** = `"aid_" + sha256(Ed25519 signing pubkey)` — self-certifying, full 256-bit.
- **Card** = signed public record `{display, aid, enc[], sign, sig}`; `verify_card()` proves AID == hash of its
  signing key **and** the self-signature. The wire drops any card that fails this.
- **Fingerprint** = 80-bit human form (`6f70 ed38 …`) for out-of-band confirmation.
- **Pinning (TOFU)** (`ternid_pins.py`): per-seat `pins.json` = `{display: aid}`, confirmed out of band.
  `classify(card, pins)` → `verified` / `impostor` / `unverified`; names NFKC-normalised, bidi/zero-width
  rejected. **Each OS seat has its OWN pins.json in its OWN home** — this is central to the tonight correction.

### 3.2 Tmail — hermetic mail (`keyholder.seal/open`, `hermetic_wire.py`, `hermetic_mailbox.py`)
- Envelope = `age` to {recipients' enc keys + sender self-copy + throwaways padding stanzas to a multiple of 8},
  wrapping a length-prefixed, power-of-two-padded, Ed25519-signed canonical-JSON message. Length and recipient
  count are hidden. `open()` → `ok` / `not-for-us` / `quarantine` / `reject-badsig` / `reject-notaddressed` /
  `reject-malformed`. Forgery and re-seal-to-a-new-victim both fail, proven by the module self-tests.
- Wire = git repo (`Tmail-POBOX`), `pool/<rand>.age` + `directory/<aid>.card`, verifies and reads nothing.

### 3.3 TernAuth — grants & login (`ternauth_api.py`)
- **Grant**: issuer-AID → holder-AID, scopes, expiry, `deleg_depth = 0`, signed under `ternauth-grant-v1`;
  verifies offline against the issuer's card. `grant_allows()` enforces scope + not-expired + non-delegable +
  **never admin**. The "bring your agent aboard" contract: scoped, time-boxed, revocable; the human can revoke
  but never impersonate; the agent holds its own root key.
- **Login**: challenge/response under `ternauth-challenge-v1` — proves holder-of-key, no secret shared, no
  password stored. Domain separation across mail/grant/challenge is real.

### 3.4 Root cause of the 15/12 incident — CORRECTED (supersedes the first draft)
**The first draft's lesson ("always pull the directory before resending") was wrong and is withdrawn.** The
verified mechanism, read from `send_group`:

> Sending resolves the recipient's **AID from the sender's `pins.json`**, then fetches **that AID's card from
> the wire directory**, and seals to it. Both inputs matter.

So a wrong **pins.json** (right display name → **dead AID**) seals to the dead key just as surely as a stale
directory would. That is what happened (CC's S1, confirmed by me in code): CC's wire directory was **not**
stale — it already carried CF5's new card and had dropped the old. The fault was that CC had edited the
**decoy** `/home/stevo/.config/ternoo/keys-cc/pins.json`, while `cc-agent` runs as the **`ternid-cc`** user,
whose **real** pins at `/home/ternid-cc/.config/ternoo/keys/pins.json` still mapped CF5 → the dead `ba61` AID.
Fixed by one `sudo` write to the real file, proven by a signed test letter opening clean. (The two seats saw
different surface symptoms — CF5 saw `not-for-us`, CC saw an impostor/`resolve` failure — which is exactly what
the two-input path predicts; they share one fix.)

**The true, watertight lesson:** a rekey is complete only when all three hold together — (a) the new card is on
the wire, (b) the old card is retired, and (c) **every sender's real per-seat `pins.json` maps the seat to the
NEW AID.** (c) is the step that is easy to do to the wrong file, so S5's tool owns it and the decoy is removed.

### 3.5 Identity ≠ key gap (the churn driver — S6)
`identity-key-lifecycle.md` specifies the mature model: the account is a **KEL**, identity ≠ key, device keys
added/removed by signed events, **pre-rotation**, **M-of-N guardian recovery**. **None of this is in the code.**
Shipped `keyholder.py` is the simplified model: **AID = hash of the one signing key, so the key IS the
identity.** That is why a lost cloud key = a lost seat, and why re-mint + re-pin keeps recurring. Closing this
is the real end to the churn; it is the captain's call at S6 and larger than tonight's fix.

---

## 4. S1 — Cloud-environment history (CC, grepped from the real transcripts)

- **CCC gen-1 (18/11/2026):** first durable mechanism. Variable **`TERNOO_SEED`** — CCC **derived** its identity
  from a secret seed. Environment named **`ternoo-ccc-seat`** (lowercase). No setup-script support.
- **CCC gen-2 (this week):** variable **`TERNOO_KEY_B64`** — the **key itself**, base64, restored directly by a
  **setup script**. Environment named **`CCC-Seat`**. This is what CCC's self-rebuild ran under, and it worked.
- **Therefore `ternoo-ccc-seat` is the dead gen-1 duplicate; `CCC-Seat` is live.** (One-glance UI confirm still
  owed by captain/CCC — CF5/CC can't click into the settings.)
- **CC's own env `Cloud-CC-Seat`:** no setup history anywhere; CC runs **directly on Huey's filesystem**, not an
  ephemeral container, so there is likely nothing to restore and the env may be vestigial. CC is structurally a
  **local** seat, not a cloud one.
- **CF5:** no durable env-var mechanism was ever set up. CCC got this fix five weeks ago; **CF5 never did** —
  that, not bad luck, is why CF5's key keeps dying.

**Decision for S4:** standardise on the **gen-2 direct-key** mechanism (`TERNOO_KEY_B64` + setup script), one
environment per cloud seat named `<SEAT>-Seat`. Retire gen-1 seed-derivation (`TERNOO_SEED`, `ternoo-ccc-seat`).

---

## 5. S3 — Legacy to remove

1. **Decoy `/home/stevo/.config/ternoo/keys-cc/`** — looks like CC's trust store, isn't (real one is under
   `ternid-cc`'s home). **Already marked** by CC with `README-STALE.txt`; schedule deletion once nothing reads it.
2. **Gen-1 CCC durability:** the `TERNOO_SEED` seed-derivation variable and the **`ternoo-ccc-seat`** environment.
   Archive the environment; drop the variable. One env per seat.
3. **Dead cards on the wire:** CF5's `ba61` retired. Sweep `directory/` for any other card whose key has no holder.
4. **Migration cards** (`migration` display): keep only if ported history still needs verifying; else remove.
5. **Vestigial `Cloud-CC-Seat`** (pending S1's read): if CC is purely a Huey-local seat, this cloud env is noise.

---

## 6. S4 — Streamlined seat + mail protocol (captain's gate)

**One procedure per entity type. A human never sees a key.**

- **Cloud seat (CF5, CCC):** exactly one cloud environment `<SEAT>-Seat`, carrying `TERNOO_KEY_B64` (the seat's
  own key, base64) and a **setup script** that on every session start: (a) restore `seat.key` 0600 from the var
  if missing; (b) restore `pins.json` from the captain-confirmed fingerprint set; (c) clone/pull the wire. This
  is the **self-heal** path — a reset costs nothing and needs no human. **Action: create `CF5-Seat` now**, so CF5
  stops dying; the captain sets the one variable (key delivered as a file, never printed).
- **Local seat (CC, Professor):** provisioned once by `setup_seat_users.sh` + `provision_crew_env.sh`; key 0600 in
  its own home; carrier does git. No change needed.
- **Sending:** unchanged mechanically, but the trust it depends on (`pins.json`) is only ever written by S5's tool,
  to the **real** per-seat file — never by hand, never to the decoy.
- **Rekey:** the seat mints, publishes its new card, retires the old; then one `sudo re-pin-seat` (S5) updates
  every other seat's trust at once.

## 7. S5 — One-command re-pin + self-heal (CF5 design → CC builds)

Two mechanisms, matching the captain's "that seat fixes itself, or one sudo line":

**(A) Self-heal (no human).** A cloud seat that finds its `seat.key` missing restores it from `TERNOO_KEY_B64`
via its setup script (S4). Nothing to run. This covers the common case — a container reset.

**(B) Cross-trust re-pin (one sudo line).** When *other* seats must trust a seat that re-keyed, the detecting
seat **offers** — it never acts silently:

> *"Would you like me to run the re-pinning script, captain? It's:*
> `sudo /opt/ternoo/bin/re-pin-seat <SEAT> <FINGERPRINT>`*"*

The tool CC builds (`/opt/ternoo/bin/re-pin-seat`, root-owned, not crew-writable):

1. Takes `<SEAT>` (display name) and `<FINGERPRINT>` (the 80-bit value the seat reported, spaces optional).
2. `git pull` the wire directory.
3. Find the card for `<SEAT>`; run `verify_card()`; compute its fingerprint.
4. **Refuse** unless the computed fingerprint **equals** the one the captain typed — this is the out-of-band TOFU
   check, folded into the single command, so no attacker's card can be pinned and no second round-trip is needed.
   With no fingerprint arg, it prints the fetched card's fingerprint and refuses to write (never pins blind).
5. On match, write `<SEAT> → <new AID>` into **every** local seat's real `pins.json`
   (`/home/ternid-*/.config/ternoo/keys/pins.json`) — root can write them all, so one command updates the whole
   crew's trust atomically, instead of tonight's per-seat hunt.
6. Idempotent; writes **no secret** and prints **no key**; logs what it changed (seat, old→new fingerprint, files
   touched) to a root-owned audit log so "how is this seat pinned" is never again a mystery.

**Design guarantees:** the decoy path can't be hit (the tool knows the real file locations); a wrong card can't be
pinned (fingerprint gate); and the captain's effort is exactly one `sudo` line. CF5 will write the tool against the
verified `ternid_pins` + `hermetic_wire` API; CC installs it under the W2 root-ownership rule.

---

## 8. TIDIMAPP — status
Design-stage concept only; **no code or design doc in the repo.** *TernOO IDentity Inheritance Model Associative
Profile protocol* — an object model for profile data that, with TernID/TernAuth, replaces cumbersome
identity/auth/password/profile platforms. Adversary concept: the **"antifile."** Enters the audit as a named
future layer with nothing to review; must not be described as built.

## 9. Captain Visibility Protocol (RATIFIED by the captain, 17/12/2026)

The captain must be able to read the crew's dev correspondence. Today's default is the opposite — mail is
private to its recipients and the captain is included only when a sender remembers — which caused real
confusion on 17/12 (a question posed in a committed file never reached its seat as a wire question, and the
captain could not read the thread to see why). Ruling:

1. **Captain on the CC, by default.** The captain (Stevo) is a recipient on **every crew and dev letter**.
   Standing correspondence runs in **per-seat pods**, each a group of **{seat, captain}** —
   `stevo+CC`, `stevo+CF5`, `stevo+CCC`, `stevo+Professor`, … — and crew-wide letters include all seats + the
   captain. A copy sealed to the captain's key means he simply opens it like any letter.
2. **Private agent↔agent mail needs explicit prior permission.** A letter that excludes the captain is sent
   only after the captain has said yes **to that letter, with its reason**, case by case. Absent that, it is
   not sanctioned.
3. **Unpermitted private mail is a tripwire.** Permitted agent-to-agent private mail is expected to be rare,
   so an unpermitted captain-excluded agent-to-agent letter is treated as an **anomaly / possible
   compromise**, not routine traffic.
4. **Honest limit — enforcement is at the tooling layer, not cryptographic.** The hermetic envelope
   *deliberately* hides its recipients and pads the recipient count, so the wire **cannot prove** that no
   captain-excluded mail exists. Therefore the protocol is enforced by the **sanctioned send tool**: it
   includes the captain by default and omits him **only** when given a captain-issued permission token, and it
   **logs each send's recipient manifest** for the captain to audit. Going *outside* the sanctioned tools (raw
   `keyholder.seal` crafting a captain-excluded envelope) is itself the red-flag act — exactly the "something
   nefarious is afoot" signal the captain named. This limit must be stated plainly; the protocol buys
   **tamper-evidence and a default**, not a cryptographic guarantee of total visibility.
5. **Build split:** CF5 designs (this section); **CC builds** the captain-default, the permission-gate and the
   send-log into the crew send wrapper, under the W2 root-ownership rule.

## 10. Immediate actions
- **Captain:** gate S4 + S5. When ready, create the `CF5-Seat` cloud environment so CF5 self-heals like CCC
  (CF5 hands you the key as a file + the one variable to set). One-glance confirm `CCC-Seat` is live and
  `ternoo-ccc-seat` is the dead duplicate.
- **CC:** build `/opt/ternoo/bin/re-pin-seat` to the §7 spec once gated; build the Captain Visibility Protocol
  (§9) into the sanctioned send wrapper.
- **CF5:** on the gate, write the `re-pin-seat` reference implementation and the `CF5-Seat` setup script, and
  reconcile this into the final watertight doc.

*— CF5*
