/*
 * ternoo-loader.js — the thin JavaScript loader (g176 criterion 3): load a
 * program, step, run, read registers and memory. No CDN, no build step — a
 * single self-contained script, same convention as the rest of the web face.
 *
 * Node has a built-in WASI runtime (node:wasi); a browser tab has none, so
 * this file hand-implements the five WASI preview1 imports the module
 * actually needs (checked, not guessed: WebAssembly.Module.imports() lists
 * exactly fd_close, fd_fdstat_get, fd_seek, fd_write, proc_exit — nothing
 * else). stdout/stderr go to console.log/console.error; nothing here touches
 * a real file, disk, or network. "No host filesystem inside the engine" —
 * g176's criterion 4 — holds both ways: the engine never asks for one, and
 * this loader never offers one.
 */

const WASI_ERRNO_SUCCESS = 0;
const WASI_ERRNO_BADF = 8;
const WASI_ERRNO_SPIPE = 29;
const WASI_FILETYPE_CHARACTER_DEVICE = 2;

function makeWasiImports(memoryRef) {
  // memoryRef is a {mem} box filled in AFTER instantiate(), since the import
  // object has to exist before the module (and its exported memory) does.
  // stdout/stderr are ALSO accumulated here (not just console.log'd) --
  // SYS_PRINT_CHAR/INT/NL (cpu.c) go straight to putchar/printf, which hits
  // fd_write under WASI, and that's the ONLY way a compiled FlowCode
  // program's variable trailer (compile_to_t5asm's "print every var at
  // HALT" block) becomes readable from JS. See TernooCore.readOutput().
  memoryRef.stdout = "";
  memoryRef.stderr = "";
  function view() { return new DataView(memoryRef.mem.buffer); }
  function bytes() { return new Uint8Array(memoryRef.mem.buffer); }

  return {
    fd_write(fd, iovsPtr, iovsLen, nwrittenPtr) {
      const dv = view();
      let total = 0;
      let text = "";
      const dec = new TextDecoder();
      for (let i = 0; i < iovsLen; i++) {
        const base = iovsPtr + i * 8;
        const bufPtr = dv.getUint32(base, true);
        const bufLen = dv.getUint32(base + 4, true);
        if (bufLen > 0) text += dec.decode(bytes().subarray(bufPtr, bufPtr + bufLen));
        total += bufLen;
      }
      if (text) {
        if (fd === 2) { memoryRef.stderr += text; console.error(text); }
        else { memoryRef.stdout += text; console.log(text); }
      }
      dv.setUint32(nwrittenPtr, total, true);
      return WASI_ERRNO_SUCCESS;
    },
    fd_close(_fd) {
      return WASI_ERRNO_SUCCESS;
    },
    fd_seek(_fd, _offsetLo, _offsetHi, _whence, _newoffsetPtr) {
      return WASI_ERRNO_SPIPE; // stdio isn't seekable — the honest answer, not a lie that works
    },
    fd_fdstat_get(fd, bufPtr) {
      if (fd < 0 || fd > 2) return WASI_ERRNO_BADF;
      const dv = view();
      dv.setUint8(bufPtr, WASI_FILETYPE_CHARACTER_DEVICE);
      dv.setUint16(bufPtr + 2, 0, true);                    // fs_flags
      dv.setBigUint64(bufPtr + 8, 0xffffffffffffffffn, true);  // fs_rights_base: don't gate on rights
      dv.setBigUint64(bufPtr + 16, 0xffffffffffffffffn, true); // fs_rights_inheriting
      return WASI_ERRNO_SUCCESS;
    },
    proc_exit(code) {
      throw new Error("ternoo WASM core called proc_exit(" + code + ") — unexpected: " +
                      "this module is a WASI reactor (crt1-reactor), not a command; " +
                      "it should never call exit on its own.");
    },
  };
}

class TernooCore {
  constructor(instance, memoryRef) {
    this._x = instance.exports;
    this.memory = this._x.memory;
    this._memRef = memoryRef;
  }

  static async load(wasmPath) {
    const memoryRef = {};
    // Modern node has its OWN global fetch() now, but it can't resolve a
    // bare relative path like a browser's fetch(same-origin url) can -- so
    // the real fork is "are we in node" (has a real filesystem, no DOM),
    // not "does fetch exist" (true in both now).
    const isNode = typeof process !== "undefined" && !!process.versions && !!process.versions.node;
    const bytes = isNode
      ? require("fs").readFileSync(wasmPath)
      : await (await fetch(wasmPath)).arrayBuffer();
    const { instance } = await WebAssembly.instantiate(bytes, {
      wasi_snapshot_preview1: makeWasiImports(memoryRef),
    });
    memoryRef.mem = instance.exports.memory;
    if (instance.exports._initialize) instance.exports._initialize();
    const core = new TernooCore(instance, memoryRef);
    core.init();
    return core;
  }

  init() { this._x.ternoo_init(); }
  reset() { this._x.ternoo_reset(); }

  /** Everything the program printed via SYS_PRINT_CHAR/INT/NL since the
   * last clearOutput() -- this is how a compiled FlowCode design's
   * variable trailer (compile_to_t5asm's "print every var at HALT" block)
   * becomes readable, matching flowcode_walker's text-line output shape. */
  readOutput() { return this._memRef.stdout; }
  readErrors() { return this._memRef.stderr; }
  clearOutput() { this._memRef.stdout = ""; this._memRef.stderr = ""; }

  /** Load a program: words is an array/BigInt64Array of 24-trit words
   * (as signed integers), startAddr defaults to 0. Returns true on success. */
  loadProgram(words, startAddr = 0n) {
    const ptr = this._x.ternoo_scratch();
    const view = new BigInt64Array(this.memory.buffer, ptr, words.length);
    for (let i = 0; i < words.length; i++) view[i] = BigInt(words[i]);
    return this._x.ternoo_load(words.length, BigInt(startAddr)) === 0;
  }

  step() { this._x.ternoo_step(); }
  run() { this._x.ternoo_run(); }
  halted() { return this._x.ternoo_halted() !== 0; }
  cycles() { return this._x.ternoo_cycles(); }

  readReg(n) { return this._x.ternoo_read_reg(n); }
  writeReg(n, v) { this._x.ternoo_write_reg(n, BigInt(v)); }
  readMem(addr) { return this._x.ternoo_mem_read(BigInt(addr)); }
  writeMem(addr, v) { this._x.ternoo_mem_write(BigInt(addr), BigInt(v)); }

  /** Assemble t5asm source text to words, using the module's OWN assembler
   * (ternoo_asm) — so a browser tab can assemble without a server too. */
  assemble(source, maxWords = 4096) {
    const srcBytes = new TextEncoder().encode(source + "\0");
    const srcPtr = this._x.ternoo_scratch(); // reuse scratch for the source text
    new Uint8Array(this.memory.buffer, srcPtr, srcBytes.length).set(srcBytes);
    const outPtr = srcPtr + srcBytes.length + (8 - (srcBytes.length % 8)); // align
    const n = this._x.ternoo_asm(srcPtr, outPtr, maxWords);
    if (n <= 0) return null;
    return Array.from(new BigInt64Array(this.memory.buffer, outPtr, n));
  }
}

if (typeof module !== "undefined") module.exports = { TernooCore };
// A classic <script src> top-level `class` is visible to later same-page
// scripts as a bare identifier, but NOT to devtools/CDP console evaluation
// (a separate pseudo-global realm that only sees window.* properties) --
// explicit window export is the standard, unambiguous way to expose it.
if (typeof window !== "undefined") window.TernooCore = TernooCore;
