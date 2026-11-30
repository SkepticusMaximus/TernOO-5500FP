#!/usr/bin/env python3
"""TernAuth API — a platform-agnostic identity + overlay-auth surface.

The "bring your agent aboard" idea (docs/design/CC-Bring-Your-Agent-Aboard.md) in a form an
*external* app can `import` and use — think "like Google Auth", but the host owns none of your
stack. A seat is a self-certifying Keyholder (AID = sha256 of its Ed25519 signing key); a human
VOUCHES for an agent and GRANTS it scoped, time-boxed, revocable authority; the agent holds its
own root key throughout, and the human can revoke/retire but never impersonate.

This module reuses `keyholder`'s crypto (Ed25519) and nothing else — no mail, no filesystem
layout, no git wire, no TernOO-internal assumptions. It exposes:

    identity(keyfile)                 -> {aid, display, fingerprint, card}
    verify_card(card)                 -> bool            (a card proves itself)
    fingerprint(aid)                  -> str             (human-checkable 80-bit form)
    load_keyholder(keyfile)           -> Keyholder       (when you need to sign)

    Grant(issuer_aid, holder_aid, scopes, expiry, deleg_depth=0, sig="")
      .issue(issuer_keyholder, holder_aid, scopes, expiry)  -> signed Grant  (classmethod)
      .canonical() / .to_dict() / Grant.from_dict(d)
    verify_grant(grant, issuer_card)  -> bool            (issuer really signed this grant)
    grant_allows(grant, scope, now)   -> bool            (scope + not-expired + no-deleg + no-admin)

    issue_challenge()                 -> nonce (hex)     login: prove holder-of-key, no key shared
    sign_challenge(keyholder, nonce)  -> sig (hex)
    verify_challenge(card, nonce, sig)-> bool

Domain separation: grants and challenges sign under their *own* context strings, so a signature
minted for one can never be replayed as the other, nor as a mail message (`keyholder.SIG_CONTEXT`).
"""
import hashlib
import json
import os
import secrets
import sys
import time
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keyholder as _kh
from keyholder import Keyholder, verify_card
from ternid_pins import fingerprint

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GRANT_V = 1
GRANT_CONTEXT = b"ternauth-grant-v1"
CHALLENGE_CONTEXT = b"ternauth-challenge-v1"
NONCE_BYTES = 32

# Reserved scopes a brought-aboard grant may never carry (design doc §6: scoped, DELEG_DEPTH 0,
# NO admin). A grant that names any of these is void regardless of expiry/signature.
ADMIN_SCOPES = frozenset({"admin", "*", "root", "owner"})


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def _sign_pub(card):
    return Ed25519PublicKey.from_public_bytes(bytes.fromhex(card["sign"]))


# ── identity ──────────────────────────────────────────────────────────────────────────
def load_keyholder(keyfile, passphrase=None):
    """Load a seat's Keyholder from its own 0600 key file (so you can sign/seal/grant)."""
    return Keyholder.load(keyfile, passphrase=passphrase)


def identity(keyfile, passphrase=None):
    """Public identity of the seat whose key lives at `keyfile`.

    Returns {aid, display, fingerprint, card} — no private material. The `card` is the seat's
    signed public key card (what a verifier pins and checks); `fingerprint` is the 80-bit
    human-readable form of the AID for out-of-band confirmation.
    """
    kh = load_keyholder(keyfile, passphrase=passphrase)
    card = kh.card()
    return {"aid": kh.aid, "display": kh.display,
            "fingerprint": fingerprint(kh.aid), "card": card}


# ── grants (vicarious, scoped, revocable authority) ─────────────────────────────────────
@dataclass
class Grant:
    """A human (or any issuer seat) granting a holder seat scoped, time-boxed authority.

    AID-to-AID and self-contained: it names the issuer and holder by their self-certifying AIDs
    and carries the issuer's signature, so it verifies offline against the issuer's card with no
    directory lookup. `deleg_depth` is 0 — the holder may NOT re-delegate (no delegation chains in
    this model). Revocation is out-of-band (the issuer stops honouring / publishes a revocation);
    short `expiry` is the first line of defence.
    """
    issuer_aid: str
    holder_aid: str
    scopes: list
    expiry: int                 # epoch seconds; the grant is dead at/after this instant
    deleg_depth: int = 0
    sig: str = ""               # hex Ed25519 signature by the issuer over canonical()

    def _core(self):
        """The signed-over content (everything but the signature), canonicalised."""
        return {"v": GRANT_V, "issuer_aid": self.issuer_aid, "holder_aid": self.holder_aid,
                "scopes": sorted(str(s) for s in self.scopes),
                "expiry": int(self.expiry), "deleg_depth": int(self.deleg_depth)}

    def canonical(self):
        """Deterministic bytes the issuer signs (and a verifier re-derives). Order-independent in
        scopes; identical inputs → identical bytes → identical signature."""
        return _canon(self._core())

    @classmethod
    def issue(cls, issuer_keyholder, holder_aid, scopes, expiry, deleg_depth=0):
        """Mint a signed grant. The issuer signs with its OWN private key — the one thing the host
        never holds. `expiry` is epoch seconds (use time.time() + ttl)."""
        g = cls(issuer_aid=issuer_keyholder.aid, holder_aid=holder_aid,
                scopes=list(scopes), expiry=int(expiry), deleg_depth=int(deleg_depth))
        g.sig = issuer_keyholder.sign_priv.sign(GRANT_CONTEXT + g.canonical()).hex()
        return g

    def to_dict(self):
        """Wire/JSON form — ship this anywhere; it re-verifies standalone."""
        d = self._core()
        d["sig"] = self.sig
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(issuer_aid=d["issuer_aid"], holder_aid=d["holder_aid"],
                   scopes=list(d["scopes"]), expiry=int(d["expiry"]),
                   deleg_depth=int(d.get("deleg_depth", 0)), sig=d.get("sig", ""))


def verify_grant(grant, issuer_card):
    """True iff `issuer_card` is a valid card, it IS the grant's named issuer, and its key signed
    the grant. This proves authenticity only — call grant_allows() for policy (scope/expiry)."""
    try:
        if not verify_card(issuer_card):
            return False
        if issuer_card.get("aid") != grant.issuer_aid:
            return False
        _sign_pub(issuer_card).verify(bytes.fromhex(grant.sig),
                                      GRANT_CONTEXT + grant.canonical())
        return True
    except Exception:
        return False


def grant_allows(grant, scope, now=None):
    """Policy check (NOT a signature check — verify_grant first): does this grant authorise
    `scope` right now? True iff the scope is listed, the grant has not expired, it is non-
    delegable (deleg_depth 0), and it carries no reserved admin scope and `scope` is not one."""
    now = time.time() if now is None else now
    if grant.deleg_depth != 0:
        return False                                  # no delegation chains in this model
    if ADMIN_SCOPES & set(grant.scopes):
        return False                                  # a grant that claims admin is void
    if scope in ADMIN_SCOPES:
        return False                                  # admin is never grantable here
    if now >= grant.expiry:
        return False                                  # expired
    return scope in grant.scopes


# ── login / challenge (holder-of-key proof) ─────────────────────────────────────────────
def issue_challenge():
    """A fresh random nonce (hex). The verifier hands this to the claimant and keeps a copy to
    check the signature against — single-use; never reuse one."""
    return secrets.token_hex(NONCE_BYTES)


def sign_challenge(keyholder, nonce):
    """The claimant signs the verifier's nonce with its private key. The key never leaves the
    claimant's side; only this signature does."""
    return keyholder.sign_priv.sign(CHALLENGE_CONTEXT + nonce.encode()).hex()


def verify_challenge(card, nonce, sig):
    """True iff `sig` is a valid signature of `nonce` by the key in `card` (and the card itself
    self-verifies). Proves the claimant holds the private key for that AID — a login, no secret
    shared and no password stored."""
    try:
        if not verify_card(card):
            return False
        _sign_pub(card).verify(bytes.fromhex(sig), CHALLENGE_CONTEXT + nonce.encode())
        return True
    except Exception:
        return False


def _selftest():
    import tempfile
    print("TernAuth API self-test (identity · grant · challenge)")
    tmp = tempfile.mkdtemp()
    issuer = Keyholder("Captain")
    kf = os.path.join(tmp, "holder.key")
    holder = Keyholder("CC")
    holder.save(kf)

    ident = identity(kf)
    assert ident["aid"] == holder.aid and ident["display"] == "CC"
    assert verify_card(ident["card"])
    print("  identity:", ident["display"], ident["fingerprint"], "card self-verifies ✓")

    now = int(time.time())
    g = Grant.issue(issuer, holder.aid, ["mail:send", "mail:read"], now + 3600)
    assert verify_grant(g, issuer.card())
    assert grant_allows(g, "mail:send", now)
    assert not grant_allows(g, "fs:write", now)                    # wrong scope
    assert not grant_allows(g, "mail:send", g.expiry + 1)          # expired
    assert not verify_grant(g, Keyholder("Someone").card())        # wrong issuer card
    print("  grant: allows mail:send · rejects wrong-scope / expired / wrong-issuer ✓")

    nonce = issue_challenge()
    sig = sign_challenge(holder, nonce)
    assert verify_challenge(holder.card(), nonce, sig)
    assert not verify_challenge(holder.card(), issue_challenge(), sig)   # replay/other nonce
    assert not verify_challenge(issuer.card(), nonce, sig)              # wrong key
    print("  challenge: holder proves key; wrong nonce / wrong key rejected ✓")
    print("ALL GREEN — identity + overlay auth, platform-agnostic, key never shared.")


if __name__ == "__main__":
    _selftest()
