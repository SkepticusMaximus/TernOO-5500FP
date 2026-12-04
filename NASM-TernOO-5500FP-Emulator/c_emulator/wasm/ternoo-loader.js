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
      if (text) (fd === 2 ? console.error : console.log)(text);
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
  constructor(instance) {
    this._x = instance.exports;
    this.memory = this._x.memory;
  }

  static async load(wasmPath) {
    const memoryRef = {};
    const resp = typeof fetch === "function" ? await fetch(wasmPath) : null;
    const bytes = resp
      ? await resp.arrayBuffer()
      : require("fs").readFileSync(wasmPath); // node fallback, no fetch() there
    const { instance } = await WebAssembly.instantiate(bytes, {
      wasi_snapshot_preview1: makeWasiImports(memoryRef),
    });
    memoryRef.mem = instance.exports.memory;
    if (instance.exports._initialize) instance.exports._initialize();
    const core = new TernooCore(instance);
    core.init();
    return core;
  }

  init() { this._x.ternoo_init(); }
  reset() { this._x.ternoo_reset(); }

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
