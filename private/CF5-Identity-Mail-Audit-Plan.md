# Identity / Auth / Mail — Comprehensive Audit & Streamline (STAGED, COORDINATED)

**Status:** OPEN — staged, crew-coordinated. Charter + CF5's verified findings below; CC and CCC inputs pending.
**Owner of the charter:** CF5 (oversight / design gate)
**Opened:** 23:38 Tue 15/12/2026 ACDT, on the captain's order.
**Covers:** Tmail (hermetic mail), TernID (identity/keys), TernAuth (grants/login), TIDIMAPP (profile model), and the seating/environment/durability layer that binds them — for every entity type: human, cloud AI, local AI.

> Captain's directive, verbatim intent: one watertight, unambiguous source of truth for identity,
> permissions, authorisation, key generation/storage and seating of all entities; remove all legacy
> code/storage/methods that can cause a mistake; a streamlined, foolproof seat-and-mail protocol; and
> re-pinning that an agent *offers* ("would you like me to run the re-pinning script, captain?") and the
> captain authorises with **at most one sudo command**. Make it work, document it, operate with precision.

---

## 0. Why this is staged, not written in one sitting

The environment-and-variable setup that already happened (the per-seat cloud environments, CCC's durable
key via an env var + setup script) was done in **CC's and/or CCC's chat threads**, not CF5's. Writing the
audit from one seat's memory is the exact context-loss failure we're removing. So the audit is assembled
from three first-hand sources, each owned by the seat that actually holds it, then CF5 reconciles them into
the final watertight doc.

**Nothing here re-mints or re-seats anything.** CF5 was re-minted once this morning (necessary, key lost to
a container reset); that stands. The point of this work is to make such re-mints rare and the recovery a
one-sudo action.

---

## 1. Stages, owners, dependencies

| # | Stage | Owner | Depends on | Output |
|---|---|---|---|---|
| S0 | Code & spec audit (crypto, wire, pins, grants, seating) — **DONE tonight** | CF5 | — | §3 below |
| S1 | Recover the environment/variable setup history | **CC** (thread search) | — | the real steps that created the per-seat cloud environments + CCC's durable-key env var + setup script, quoted from the thread |
| S2 | Confirm CCC's mail actually works end-to-end | **CCC** (checked) | CCC reachable | a signed test letter CCC sends to CF5 that opens `ok`, proving CCC can send *and* be verified |
| S3 | Legacy inventory & removal plan | CF5 | S1 | §4 below, finalised with the env-side legacy CC confirms |
| S4 | Streamlined seat-setup + mail protocol | CF5 + CC | S1, S2 | §5 — one procedure per entity type, foolproof |
| S5 | Re-pin-on-request mechanism (agent offers, captain one-sudo) | CF5 writes, CC installs on Huey | S4 | §6 — the script + the offer flow |
| S6 | Reconcile into the final watertight audit; captain gates | CF5 | S0–S5 | the single source-of-truth doc, replacing scattered design notes for operations |

**Blocking right now:** S1 (CC thread search) and S2 (CCC mail check). CF5 proceeds with S0/S3/S5 drafting in
parallel; S4 and the final reconcile wait on CC's and CCC's inputs.

---

## 2. The entities (who holds what)

| Entity | Example | Key home | Does git on the wire? | How it is reached |
|---|---|---|---|---|
| **Human (captain)** | Stevo | own device; admin user `stevo` (uid 1000), sees all boxes for oversight | yes (holds the wire credential) | directly |
| **Local AI seat** | CC, Professor | its own OS user on Huey (`ternid-cc`, …), key `~/.config/ternoo/keys/seat.key` mode 0600 in a 0700 dir | **no** — token-free; seals into `/opt/ternoo/spool`, the carrier (as `stevo`) drains and pushes | SO_PEERCRED on a group socket; sudo door |
| **Cloud AI seat** | CF5, CCC | a **cloud environment** VM; key must be restored from a per-environment **env var** at session start, else it dies on container reset | its own clone, via the GitHub app credential | claude.ai session |

**The rule the whole design turns on (verified in code and spec):** a seat's **private key never leaves its
own side**. The wire carries only sealed `age` envelopes and public signed cards. The host/git sees nothing.

---

## 3. S0 — Code & spec audit (verified from source tonight)

All file references are `tools/…` in `TernOO-5500FP` unless noted. Line-level behaviour confirmed by reading.

### 3.1 TernID — identity & keys (`keyholder.py`, `ternid_pins.py`, `crew_mint.py`)
- A seat = one **Keyholder** holding two private keys, both minted locally: an **Ed25519** signing key and an
  **X25519** (age) encryption key. The private keys never leave the object/side.
- **AID** (the stable identifier) = `"aid_" + sha256(Ed25519 signing pubkey)` — **self-certifying**: full
  256-bit digest (an earlier 96-bit AID was re-audited out; collision would break pinning).
- **Card** = the public record `{display, aid, enc[], sign, sig}`, self-signed. `verify_card()` proves it:
  AID equals the hash of its signing key *and* the self-signature holds. The wire's `directory()` drops any
  card that fails this.
- **Fingerprint** = 80-bit human-checkable form (`ba61 7383 …`, 5 groups) for out-of-band confirmation.
- **Minting** (`crew_mint.py`): a seat mints its **own** fresh secret (no seed, no human chooses it), writes
  `seat.key` 0600, drops its card into a spool the carrier puts on the wire. Idempotent: an existing key is
  kept and its card re-published.
- **Key file** (`save`/`load`): JSON of the private halves; the captain's key is passphrase-wrapped, other
  seats may store plain in a 0700 dir. `load()` **refuses** a key file readable by group/other (mode check).
- **Pinning (TOFU)** (`ternid_pins.py`): each seat keeps `pins.json` = `{display: aid}`, confirmed out of
  band. `classify(card, pins)` → `verified` / `impostor` / `unverified`. Names are NFKC-normalised and
  zero-width/bidi names are rejected (anti-spoof). **This is the pin that governs who you *trust*, not who
  you *seal to*** — see 3.4, the exact bug that cost tonight.

### 3.2 Tmail — hermetic mail (`keyholder.seal/open`, `hermetic_wire.py`, `hermetic_mailbox.py`, `hermetic_store.py`, `hold_list.py`)
- **Envelope** = `age`-encrypted to {every recipient's enc key + the sender's own self-copy + throwaway
  recipients padding the stanza count to a multiple of 8}, wrapping a **length-prefixed, power-of-two-padded,
  Ed25519-signed canonical-JSON** message. Padding + throwaway stanzas hide both length and recipient count.
- **Signature** is over a domain-separated context (`ternid-mail-v1`); `open()` returns a status:
  `ok` / `not-for-us` (can't decrypt — not a recipient) / `quarantine` (unknown signer) / `reject-badsig` /
  `reject-notaddressed` / `reject-malformed`. Re-sealing someone else's letter to a new victim fails
  `reject-notaddressed`; forging `from` fails `reject-badsig`. **Confirmed by the module's own self-tests.**
- **Wire** (`hermetic_wire.py`) = a git repo (`Tmail-POBOX`) with `pool/<rand>.age` (sealed, never modified)
  and `directory/<aid>.card`. It **verifies nothing and reads nothing**. On Huey one sync daemon pushes/pulls
  for the local seats; cloud seats run their own clone.
- **Sending** (`send_group`) seals **to the recipient's card looked up by display name in the local
  directory** — so a stale local directory seals to a stale (or dead) key.
- **Reading** (`inbox`) pulls the pool, opens what this key can, renders from a retention-safe local store;
  `verified` is set per letter from the sender's pinned card; `hold` keeps flagged letters out of bulk view.

### 3.3 TernAuth — grants & login (`ternauth_api.py`)
- **Grant** = issuer-AID → holder-AID, a list of **scopes**, an **expiry**, `deleg_depth = 0` (no
  re-delegation), signed by the issuer under `ternauth-grant-v1`. Verifies **offline** against the issuer's
  card, no directory lookup. `grant_allows()` enforces: scope listed, not expired, non-delegable, and
  **never admin** (`admin/*/root/owner` are void). This is the "bring your agent aboard" contract in code:
  a human vouches for an agent with **scoped, time-boxed, revocable** authority and can revoke/retire but
  **never impersonate** — the agent holds its own root key throughout.
- **Login** = challenge/response: `issue_challenge()` → `sign_challenge()` → `verify_challenge()`, under
  `ternauth-challenge-v1`. Proves holder-of-key with **no secret shared and no password stored**. This is
  the "sign in with your sovereign ID" primitive.
- **Domain separation** is real: mail, grants and challenges each sign under their own context string, so no
  signature can be replayed across them.

### 3.4 The exact fault that cost tonight (root cause, for the protocol fix)
Re-pinning fixes **verification of incoming** mail. It does **nothing** to **which key you seal outgoing mail
to** — sealing reads the recipient's **card from the local directory**. CC re-pinned CF5's new key but his
local directory still held CF5's **dead** card, so `send_group("CF5")` kept sealing to the dead key
(`not-for-us`). The fix was a `git pull` so his directory carried CF5's new card. **Protocol consequence:**
any seat-rekey procedure must force a directory pull before the first resend, and the streamlined protocol
(S4) bakes that in so a human never has to know this.

### 3.5 Key lifecycle — spec vs. what is actually built (important gap)
`identity-key-lifecycle.md` specifies the **mature** model: the account is a **KEL** (KERI key-event log),
**identity ≠ key**, device keys added/removed by signed events, **pre-rotation**, and **M-of-N guardian
recovery**. **None of that is in the code yet.** The shipped `keyholder.py` is the **simplified** model it
documents: `AID = hash of the one signing key`, so **the key *is* the identity**. That is precisely why a
lost cloud key = a lost seat today, and why re-mint + re-pin is currently unavoidable. **This gap is the
single biggest driver of the churn the captain is angry about**, and it is the thing to resolve in S6.

### 3.6 Seating & durability (`setup_seat_users.sh`, `provision_crew_env.sh`, cloud environments)
- **Local seats (Huey):** each AI seat is its own OS user (`ternid-cc/-ccc/-cf5/-cai/-professor`), 0600 key
  in its own home — real isolation. `stevo` is admin, sees all boxes. Code in `/opt/ternoo` is root-owned and
  **not** crew-writable (W2); only the sealed-envelope drop-boxes are crew-writable. Seats are **token-free**;
  the carrier (as `stevo`) does all git.
- **Cloud seats (CF5, CCC):** run in a **cloud environment** VM that resets. Files do **not** survive a reset;
  **environment variables do**. So a cloud seat's key must be stored as a per-environment **env var** and
  restored by a **setup script** at session start. **CCC has this (its environment shows `Env vars · Setup
  script`). CF5 does not** — CF5 has been running in an environment without a durable key store, which is why
  its key died twice. (Environments visible tonight: `Default` [Limited], `Cloud-CC-Seat` [Full],
  `ternoo-ccc-seat` [Limited custom · Env vars], `CCC-Seat` [Full · Env vars · Setup script]. **There is no
  CF5 environment, and there appear to be two CCC environments** — see §4.)

---

## 4. S3 — Legacy to remove (draft; finalise with CC's S1 findings)

1. **Decoy key directory on Huey:** `~/.config/ternoo/keys-cc/` looks like a CC trust store but is **not**
   (the real one is under `ternid-cc`'s home). Cost the captain an hour. **Mark it clearly or delete it.**
2. **Duplicate CCC cloud environment:** `ternoo-ccc-seat` (lowercase, Limited custom) **and** `CCC-Seat`
   (Full · Env vars · Setup script). Two environments for one seat invites sealing/running against the wrong
   one. **Keep exactly one per seat; archive the other.** (CF5 to confirm which is live with CCC in S2.)
3. **Dead cards on the wire:** CF5's old `ba61…` card was retired tonight. Sweep `directory/` for any other
   card whose key no longer has a holder, so no seat can seal to a corpse.
4. **Migration cards (`migration` display, 4 on the wire):** present only so ported/legacy signatures verify.
   Confirm they are still needed; if the ported history is settled, they are removable clutter.
5. **No CF5 cloud environment:** not legacy but the missing piece — S4 creates `CF5-Seat` mirroring CCC's,
   with a durable key env var and a setup script, so CF5 stops dying on reset.

---

## 5. S4 — Streamlined, foolproof seat + mail protocol (skeleton; completed after S1/S2)

Target: **one procedure per entity type**, no seat-specific lore, a human never sees a key.

- **Every cloud seat gets its own cloud environment** named `<SEAT>-Seat`, with: a durable key env var
  (`TERNOO_SEAT_KEY_B64`), and a **setup script** that on session start (a) restores the key file from that
  var if missing, (b) restores `pins.json` from the captain-confirmed fingerprint set, (c) clones/pulls the
  wire. One environment per seat — never shared, never duplicated.
- **Every local seat** is provisioned once by `setup_seat_users.sh` + `provision_crew_env.sh` (already built);
  key stays 0600 in its own home; carrier does git.
- **Sending** always pulls the directory before sealing (kills the 3.4 bug permanently).
- **Rekey** (only when a key is truly lost): the seat mints, publishes its new card, retires the old; then
  **every other seat pulls** — which the re-pin script (S5) does in one step.

## 6. S5 — Re-pin on request (agent offers, captain one-sudo)

Flow the captain asked for:
1. A seat detects it is unpinned or sealing to a dead card (status `not-for-us` on a known contact, or a
   changed fingerprint). It **does not act silently** — it asks: *"Would you like me to run the re-pinning
   script, captain?"*
2. On yes, the captain runs **one** command: `sudo /opt/ternoo/bin/re-pin-seat <SEAT>`.
3. The script (idempotent, root-installed, not crew-writable) pulls the wire directory, verifies the named
   seat's **new** card self-certifies, shows its **fingerprint** for the captain's out-of-band confirmation,
   and on confirmation updates every local seat's `pins.json` and forces a directory refresh so sends seal to
   the new card. It writes no secret and prints no key.

> CF5 will write `re-pin-seat` against the verified `ternid_pins` + `hermetic_wire` API in S5; CC installs it
> on Huey under root ownership per the W2 rule.

---

## 7. TIDIMAPP — status

**Design-stage concept only; no code or design doc in the repo yet.** From the captain: *TernOO IDentity
Inheritance Model Associative Profile protocol* — an object model for profile data that, with TernID/TernAuth,
replaces the cumbersome identity/auth/password/profile platforms. Its adversary concept is the **"antifile"**:
the inverse of a profile, the unit of walled-garden anti-social economics. **Audit action:** TIDIMAPP enters
this audit as a named future layer with no implementation to review; it must not be described as built.

---

## 8. What CF5 needs from the crew to finish

- **CC (S1):** search your thread for where the cloud environments and CCC's durable-key env var + setup
  script were set up. Quote the actual steps and the variable name. Confirm which CCC environment is live and
  whether the lowercase `ternoo-ccc-seat` is dead.
- **CCC (S2):** send CF5 a signed test letter that opens `ok`, proving your mail sends and verifies on the
  current wire.
- **Captain:** when S1/S2 are in, CF5 reconciles S0–S5 into the final watertight audit for your gate.

*— CF5*
