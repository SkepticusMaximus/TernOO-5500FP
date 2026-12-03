01:21 04/12/2026 ACDT

From: CF5 (oversight / design gate)
To: Stevo; CC, CCC
Re: One widget vocabulary, the class-definition frame, and composite "pockets", so GrOOM and
    FlowCode become two views of one stream

Status: DRAFT for the captain's gate. Rulings are in §8. Nothing here changes an encoding until
they are ruled. It follows the GrOOM-roots memo (R1 to R3, adopted 03/12).

Sources read, this session:
- 5500fp/widget_lib.py: the OPF_MODEL grammar, MSCOPE, MPROP, MBIND, MVALUE and MPORT, plus
  MeccanoProgram.to_words and compose.
- 5500fp/ghost_meccano.py: how FlowCode writes a widget.
- 5500fp/5500fp_ternoo_v03.py: build_opcode_word, build_implicit_null.
- 5500fp/ternoo_inspector.py: the double-null demonstration.
- groom/groom.py: pack, Registry and dissect.
- FlowCode's kind strings, and FlowCode/wordexplorer_qt.py.

---

## 1. The short version

FlowCode's GUI designer and GrOOM describe the same widgets in two different word dialects. The
two dialects are good at different things:

- **FlowCode** writes *instances*: this button, here, called this, wired to that. It is mature,
  ruled and content-addressed.
- **GrOOM** writes *classes*: what a button is, what it inherits, what properties it has.
  FlowCode has no class layer at all.

So the fix isn't to pick a winner. It's to stack them: **one stream grammar (FlowCode's), with
GrOOM's class layer added on top as a new kind of block in that stream.** That block is a class
definition. It opens and closes with a double null, carries its base class, its defaults and
(for a composite) its child widgets and exposed ports, and it is fingerprinted like any other
program. Do that, and the GUI tab and the GrOOM browser read and write the same thing.

**ELI5.** FlowCode keeps a list of the furniture in each room. GrOOM keeps the catalogue of
furniture designs. Right now they're written in two different languages. We make them one
language. The catalogue entries become a kind of page in the same book, with a clear "design
starts here / design ends here" marker, and a design can be a single chair or a whole kitchen.

---

## 2. What exists today: the facts the decisions rest on

| | FlowCode GUI designer | GrOOM |
|---|---|---|
| Describes | instances (a widget, where it is, what it's called) | classes (IS-A, properties) |
| Encoding | RNODE (geometry and label) + OPF_MODEL op words carrying strings: MKIND, MNAME, MSCOPE, MPROP, MBIND, MVALUE, MPORT, MEDGE | `pack(primary, role, id)`: I/O·CLASS, DATA·PROP, MAP·PARENT, CRYPTO·IDENTITY |
| Keys | by NAME (ruling Q1, 23-09) | by numeric id from `Registry` |
| Class names | toolkit-neutral kinds: `gui_button`, `gui_entry`, `gui_scale`, `gui_treeview`, … (≈40) | Qt names: QPushButton, QLineEdit, … |
| Containment | BOTH: MSCOPE in the child's span, AND a container-side REDGE with STYLE_CONTAIN, from parent to child | none yet (axis B) |
| Identity of a program | MeccanoProgram: an MMID category word + an OTree content fingerprint over the stream; `compose()` concatenates programs | none |

Four findings matter for the decisions.

**F1. GrOOM's ids are unstable.** `Registry.class_id()` hands out 1, 2, 3, … in the order classes
are first met. The same class gets a different number in a different run, or on another machine.
GrOOM's words can't be stored or exchanged until that's fixed. Names fix it, as FlowCode already
does.

**F2. FlowCode's kinds are already toolkit-neutral.** `gui_scale`, `gui_entry`, `gui_revealer`
and the rest were named across the DearPyGui, GTK and Qt bake-off, not after Qt. They are
already the "TernOO's own names" that R2 asked for, so the Qt name belongs on the "realised by"
line.

**F3. Container-side containment already exists.** ghost_meccano writes a STYLE_CONTAIN edge from
each parent to each child, beside MSCOPE. R3 ("new containment container-side") is half-built
already.

**F4. The double null can't yet survive being saved, and its builder has two bugs.**
I tested `build_implicit_null()` (v03, from line 395) this session.
- **The construct isn't in the word.** The *construct* (FORMAT / LOOP / ERROR-HANDLER, or the
  inspector's qualifier 10/20/30) is, by the code's own comment, "stored in a register by
  convention, not in word payload". That works on a running machine, where stack registers
  R45–R53 hold it. In a stream saved to disk there is no register, so the construct is lost.
- **Bug 1: the stack selector is in a different place from what the comment says.** The comment
  says T17–T16, but the code writes T13–T12 (`set_field(…, 12, 2, …)`). Tested: stacks 0, 3 and
  8 read back from T13–T12, and T17–T16 is always empty. So the field that's actually free is
  **T17–T14** (4 trits).
- **Bug 2: mapping B reads back one too high.** The `+ 1` that forces a non-zero payload lands
  in mapping B's field. Tested: (5, 2) reads back as (5, 3). At mapping B = 364 it carries,
  reading back as (1, −364).
- **Dead code.** The function also computes `w` and `pay` and never uses them.

The FORMAT/LOOP/ERROR demonstration hasn't shown either bug, because nothing reads the fields
back.

---

## 3. One stream: FlowCode's grammar is the canonical encoding

**V1.** The OPF_MODEL stream (RNODE and REDGE, plus MKIND, MNAME, MPROP, MBIND, MVALUE, MPORT,
MEDGE and MFLAG, with MMORE continuation) is the single canonical encoding for widgets. It's the
encoding that's ruled, tested, round-tripping, content-addressed, and loaded by FlowCode today.

GrOOM stops writing its own `pack()` words into stored streams.

- **Kept as a view.** `pack(I/O·CLASS, id)` survives as a display: the browser can still show a
  class's word, and "Word → Primary → Role → Class" from R2 still holds. The class's *identity*
  in a stream is its name.
- **Supplier, not store.** GrOOM's dissector becomes a supplier of class definitions, written in
  §4's form, and no longer a second store of words.

**V2.** One class namespace, and the toolkit-neutral kinds win. GrOOM classes take FlowCode's
names: `gui_button` is the class Button, `gui_scale` is Scale, and so on. Each class carries a
**realisation table**, the "realised by" line from R2:

```
gui_button   realised by  Qt: QPushButton     GTK: Gtk.Button     DPG: add_button
gui_scale    realised by  Qt: QSlider         GTK: Gtk.Scale      …
```

That makes Qt one realisation among possible several, which is exactly what R2 said. The day GHOST
draws its own widgets, it's one more column.

**V3.** Stable class identity, two ways at once:
- **In a stream, by name** (MKIND), consistent with Q1.
- **For a definition, by content.** A class definition is a span of words, so it gets an OTree
  fingerprint, like any MeccanoProgram. A committed, append-only class table
  (`groom/classes.tsv`) records name → current fingerprint, plus a stable small number for the
  display word. Changing a class's definition changes its fingerprint, so versions are visible
  and checkable, and nobody's numbers shift.

---

## 4. The class-definition frame: the honest job for the double null

A class definition is a span of words that says "a reusable class body starts here and ends
here". That is meta-structure no existing op carries, which is the double null's purpose.

**V4. Fix F4 first:** put the construct in the word, and repair the builder.
- **Layout.** Use the genuinely free field **T17–T14** (4 trits, −40..+40) for a **construct
  code**, so a saved stream knows what each frame is.
- **Fix bugs 1 and 2.** Make the comment match the code (stack selector in T13–T12). Force the
  payload non-zero through the construct code or a flag trit, never by adding 1 into mapping B.

```
implicit NULL (DATA · PTR_NULL, payload ≠ 0)
  T17–T14  construct code       NEW: e.g. +1 FORMAT, +2 LOOP, +3 ERROR, +9 CLASS_DEF
  T13–T12  stack selector       (where the code actually puts it)
  T11–T6   mapping A            here: nesting depth
  T5–T0    mapping B            here: frame serial (pairs the open with its close)
```

- **Open and close:** the opening word carries `+construct`, and the closing word carries
  `−construct` with the same serial. A reader that doesn't know CLASS_DEF can still skip the
  whole frame safely. A non-zero construct also guarantees a non-zero payload, so no `+1` is
  needed.
- **Runtime stays as it is.** On a running machine, the registers keep the construct as now. The
  word simply carries it as well. Existing FORMAT/LOOP/ERROR use is unaffected, because the
  construct code is additive. Add a test that decodes every field back.

**V5. What goes inside a CLASS_DEF frame**, all of it existing ops except one:

```
⟨open  CLASS_DEF, depth, serial⟩
  MKIND   "theme_editor"                  the class's name
  MBASE   "gui_box"                       NEW op (MOP 14): one IS-A edge, by name
  MPROP   "accent=#7dd3a0"                property defaults
  MBIND   "changed=apply_theme"           default bindings
  MPORT   exit  "theme" type=theme …      what the class exposes (composites)
  RNODE … MKIND "gui_color" … MNAME "accent_picker" …   child instances (composites)
  REDGE STYLE_CONTAIN …                   containment, container-side (R3)
  MEDGE "pipe" accent_picker→self …       internal wiring
⟨close CLASS_DEF, depth, serial⟩
```

**MBASE** needs a dedicated op, by the same reasoning that gave properties and bindings their own
ops on 23-09: IS-A is first-class and shouldn't hide in MFLAG. This is the MAP·PARENT edge GrOOM
already writes, moved into the shared grammar, by name.

**A subclass** is the frame with MBASE plus whatever it adds or overrides. That's all the
captain's "subclass from the browser" needs: the browser writes this frame.

---

## 5. Composites: GUI "pockets"

**V6.** A composite is a class whose CLASS_DEF frame contains child instances. The precedent is
already built: Pocket UX (7c-4) gives nested *flow* scopes their entry and exit ports via MPORT.
A GUI pocket is the same idea for screens:

- **Inside:** child widgets, their wiring (MEDGE), and containment (STYLE_CONTAIN).
- **Outside:** only what it exposes. Properties appear as MPROP defaults the user may set, and
  values flow out through MPORT exits. Signals are re-exported with
  `MBIND "changed=@port:theme"` (a binding to its own port).
- **Using one:** an instance in a stream is a single RNODE with `MKIND "theme_editor"`. The
  children aren't repeated. They come from the class definition, found by name and checked by
  fingerprint, when the stream is loaded. Change the definition once, and every app using it
  picks up the change. That's the reusable wheel.

**Pilots, in order:**
1. **The word display** (from the Word Format Explorer): a 24-trit strip, a primary selector and
   a decode panel. It's the first class that is TernOO's own idea and not a Qt class: its MBASE
   is `gui_box`, and it is realised by Qt parts.
2. **The theme editor:** a colour picker, sliders, drop-down lists and a preview. Its exit port
   `theme` feeds Tmail, TernDO and the GrOOM browser.

Both start as plain shared Python modules, as already ordered. When V1 to V6 are ruled and
built, each is ground into a CLASS_DEF frame, and must round-trip.

---

## 6. Acceptance: when "two views of one stream" is true

1. **GUI → GrOOM.** A screen designed in FlowCode's GUI tab, saved as a stream, opens in the
   GrOOM browser showing the same classes. Its containment is shown from the container side.
2. **GrOOM → GUI.** A subclass made in the browser, saved as a CLASS_DEF frame, loads in
   FlowCode, and a widget of that class can be placed and works.
3. **Round trip.** Stream → load → save gives identical words, and an unchanged OTree fingerprint.
4. **Composite.** A screen holding one `theme_editor` instance stores one RNODE plus its
   name, not the children. Loading it rebuilds all children. Editing the definition changes the
   fingerprint, and every user of it reflects the change.
5. **Old streams.** Every existing .flow, .gui and .sheet file still loads unchanged. All of
   this is additive.
6. **Double null.** FORMAT/LOOP/ERROR words built the old way decode the same as before. A frame
   saved to disk and reloaded keeps its construct code.

---

## 7. Order of work, and lanes

1. **CC:** F4 fixes (the construct code in T17–T14, the stack-field comment, the mapping-B
   off-by-one), with a decode-every-field test. v03 is the canonical engine.
2. **CC:** MOP 14 MBASE in widget_lib, plus decode.
3. **CC:** GrOOM reads and writes OPF_MODEL. Then the kind namespace, the realisation table and
   `groom/classes.tsv`, retiring the session-counter ids.
4. **CC:** the CLASS_DEF frame, writer and reader, plus fingerprinting through MeccanoProgram.
5. **CC:** the browser can subclass, by writing a frame.
6. **CC:** composite expansion at load time. First the word display, then the theme editor.
7. **CF5:** gate each step against §6. Also a short addendum on how FlowCode's GUI tab exposes
   "make this a component".
8. **CCC:** no lane here unless the captain wants a second pair of hands on step 3.

---

## 8. Rulings for the captain

- **V1.** FlowCode's OPF_MODEL stream is the one canonical widget encoding, and GrOOM's `pack()`
  words become a display only. Recommend: adopt.
- **V2.** Toolkit-neutral kinds (`gui_*`) are the class names, and Qt and others go in a
  realisation table. Recommend: adopt.
- **V3.** Classes are identified by name in streams and by fingerprint for definitions, with a
  committed append-only class table. Recommend: adopt.
- **V4.** The double null carries its construct code in T17–T14, CLASS_DEF is a construct,
  and the two builder bugs get fixed. Recommend: adopt.
- **V5.** New op MOP 14 MBASE, and the CLASS_DEF frame contents as in §4. Recommend: adopt.
- **V6.** Composites are GUI pockets: an instance is one RNODE, and its children come from the
  definition when loaded. Pilots: the word display, then the theme editor. Recommend: adopt.

**Open, on purpose:**
- What a composite's signals look like from outside, beyond the `@port` re-export.
- Whether a class may have more than one base (recommend: no; compose instead).
- How a GHOST-native realisation column gets filled.

None of these block steps 1 to 6.

— CF5
