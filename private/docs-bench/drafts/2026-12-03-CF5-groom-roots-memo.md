23:40 03/12/2026 ACDT

From: CF5 (oversight / design gate)
To: Stevo; CC, CCC
Re: GrOOM's roots: where the object model should start, and why it doesn't need Qt to be its parent

Status: DRAFT for the captain's gate. It authorises no code beyond the browser change in §5.
Sources read: groom/groom.py, groom/README.md, 5500fp/widget_lib.py (MSCOPE, MBIND, MPROP),
CC's 03/12 analysis (g162), the 23-09 rulings (the intrinsic-versus-relational law; the
north star of a vertical model made of flat words).

## 1. The captain's instinct is right, and the ship has already ruled on it

The captain asked whether GrOOM could be *emergent* rather than a bolted-on widget kit, with
roots older than "a window with no parent". Two standing rulings from 23-09 already answer it.

**The intrinsic-versus-relational law.** A word carries only what it IS. What it belongs to
is the container's business: stream order, spans, edge words.

**The north star.** A second, vertical object model (Desktop → Window → Canvas → String →
Char) must be MADE OF flat words. Its semantics emerge, and its surface is designed.

Apply those two rulings and the question splits cleanly into two axes. Qt has been allowed to
fill both of them.

## 2. Two axes, two different homes

**Axis A: what a thing IS (classification, IS-A).** Intrinsic, so it is derived from the word
itself. GrOOM's root is the **Word**, not QObject:

```
Word                                  every GrOOM thing is made of 24-trit words
 └─ Primary (the 9 families)          I/O, DATA, MAP, CRYPTO, EXEC, NEURAL, …
     └─ Role (qualifier)              CLASS, PROP, PARENT, VALUE, IDENTITY, …
         └─ GrOOM class               Button, Label, TextEdit, …
```

This is already how dissect() writes things: a class is `I/O·CLASS`, a property is
`DATA·PROP`, an inheritance edge is `MAP·PARENT`, an identity is `CRYPTO·IDENTITY`. The
taxonomy is sitting in the words. The browser just doesn't draw it yet.

**Axis B: what a thing is IN (containment, parent/child).** Relational, so it belongs to the
container. On a booted GHOST, the instance tree would read:

```
System (GHOST) → Display → Desktop → Window → Canvas → String → Char
```

The Desktop *holds* its windows; a window does not carry "my parent is the Desktop". The
FlowCode properties pane's "parent = (top level)" is then simply true today: no container holds
that window yet. When GHOST has a desktop, the desktop lists it, and the pane reads the answer
from the container.

## 3. Where Qt belongs: a quarry, not an ancestor

The GrOOM README already says it: PySide6 is the *reference kit* the mill grinds. Qt is where
the ore comes from. It isn't the ground the model stands on. So in GrOOM's own model:

- `QObject → QWidget → QAbstractButton → QPushButton` becomes a **"realised by"** note on the
  GrOOM class Button. It's useful provenance, and it isn't IS-A.
- Everything Qt bundles into QObject, TernOO already keeps as separate, composable word
  families:
  - **signalling**: SIGNAL_ID and MBIND;
  - **properties**: MPROP and DATA·PROP;
  - **containment**: spans and edges (MSCOPE today);
  - **values**: MVALUE;
  - **identity**: CRYPTO·IDENTITY, which is a TernID identity;
  - **vectors**: NEURAL.

That is the emergence the captain is after. A GrOOM class is defined by **which word families
it takes part in**, composed rather than inherited from a single root object. "Button" emerges
as an I/O thing that takes signals, carries properties and holds a value. Nobody has to declare
it a subclass of anything.

## 4. Two cautions for the gate

**(a) MSCOPE sits awkwardly with the 23-09 law.** It rides in the *child's* span and names the
parent, so the child "knows its parent". It predates the law and it works, so this memo does NOT
propose ripping it out. It does propose that new containment (the GHOST Desktop, Display and
System) be written container-side, as the container's span listing its children or as an MEDGE
"contains" edge. And the object model should treat any MSCOPE it finds as a container relation
it computes, not as a property of the child. **Captain's ruling wanted.**

**(b) Double null is the reserved meta-signal carrier.** It is a good mechanism, and it is
tempting as a "class extension" hook. Don't spend it on classification. Axis A needs nothing
the primaries and roles don't already give. Keep double null for meta-structure no existing op
can carry.

## 5. What CC can do now, with no new architecture

In the GrOOM browser:

- Draw Axis A as the tree: **Word → Primary → Role → GrOOM class**, built from the words
  dissect() already emits.
- Move the Qt chain into a **"Realised by (reference kit)"** line on each class. Keep the
  honest "external (Qt)" label there.
- Add a **word-family profile** for each class (which of the nine primaries and which roles it
  uses). That's the first visible trace of emergence.
- Draw Axis B (containment) as a second tab later, when there's a container to show.

This replaces "external (Qt), all the way down" with an ontology that starts at the word, which
is what the captain asked for, without deciding anything that's still his to rule.

## 6. Rulings for the captain

- **R1.** The two axes, IS-A from the word and containment from the container. Recommend: adopt.
- **R2.** GrOOM's classification root is the Word, with the nine primaries as its first tier,
  and Qt shown as "realised by". Recommend: adopt.
- **R3.** MSCOPE: keep it as the stored form, and write new containment (GHOST desktop and
  upward) container-side. Recommend: adopt.

Closes g162 once ruled.

— CF5
