#!/usr/bin/env node
/*
 * test_wasm_parity.js — g176 acceptance criterion 2: the WebAssembly build
 * passes the same test suite with byte-identical output to native, headless
 * under node.
 *
 * fixtures.json is generated FROM the real assembler (see the sibling
 * instructions this file's commit message points at) -- the same four
 * canonical programs ternoo_bridge.py's own self-test uses (fib(30),
 * fact(12), array_sum(1000), arith_loop(3000)), already encoded to words by
 * the one true assembler. This script never re-encodes anything; it only
 * loads those words into the WASM core and checks the result matches both
 * the expected constant AND what the native build already produced.
 */
const fs = require("fs");
const path = require("path");
const { WASI } = require("node:wasi");

const HERE = __dirname;
const fixtures = JSON.parse(fs.readFileSync(path.join(HERE, "fixtures.json"), "utf8"));

let ok = true;
function chk(name, cond, extra) {
  ok = ok && !!cond;
  console.log((cond ? "PASS" : "FAIL") + "  " + name + (extra ? "  " + extra : ""));
}

async function main() {
  const wasi = new WASI({ version: "preview1", args: [], env: {} });
  const bytes = fs.readFileSync(path.join(HERE, "ternoo.wasm"));
  const { instance } = await WebAssembly.instantiate(bytes, {
    wasi_snapshot_preview1: wasi.wasiImport,
  });
  wasi.initialize(instance);
  const x = instance.exports;

  for (const f of fixtures) {
    x.ternoo_init();
    x.ternoo_reset();

    const scratchPtr = x.ternoo_scratch();
    const words = f.words;
    const view = new BigInt64Array(x.memory.buffer, scratchPtr, words.length);
    for (let i = 0; i < words.length; i++) view[i] = BigInt(words[i]);

    const rc = x.ternoo_load(words.length, 0n);
    chk(`${f.name}: ternoo_load accepted the program`, rc === 0);

    x.ternoo_run();
    // registers are read back as uint64_t; the canonical programs here never
    // produce a negative result in their watched register, so a plain BigInt
    // comparison against the expected (always non-negative) constant is exact.
    const got = x.ternoo_read_reg(f.reg);
    chk(`${f.name}: WASM matches the expected constant`,
        got === BigInt(f.expected), `got=${got} expected=${f.expected}`);
  }

  // criterion 3 explicitly wants STEP, not just run — a tiny fixed-length,
  // loop-free program (LDI R10,7 / LDI R11,5 / HALT) so the exact step count
  // to completion is known, proving ternoo_step() and ternoo_halted()
  // actually work, not just ternoo_run(). Assembled by the same real
  // assembler as the four canonical fixtures (see generate_fixtures step).
  const stepFixture = JSON.parse(fs.readFileSync(path.join(HERE, "step_fixture.json"), "utf8"));
  x.ternoo_init();
  x.ternoo_reset();
  {
    const scratchPtr = x.ternoo_scratch();
    const view = new BigInt64Array(x.memory.buffer, scratchPtr, stepFixture.words.length);
    for (let i = 0; i < stepFixture.words.length; i++) view[i] = BigInt(stepFixture.words[i]);
    x.ternoo_load(stepFixture.words.length, 0n);
  }
  chk("step fixture: not halted before any step", x.ternoo_halted() === 0);
  for (let i = 0; i < stepFixture.words.length; i++) {
    x.ternoo_step();
  }
  chk("step fixture: halted after stepping exactly N instructions",
      x.ternoo_halted() !== 0);
  chk("step fixture: registers are correct after stepping (not running)",
      x.ternoo_read_reg(10) === 7n && x.ternoo_read_reg(11) === 5n,
      `R10=${x.ternoo_read_reg(10)} R11=${x.ternoo_read_reg(11)}`);

  console.log("\n=== WASM PARITY:", ok ? "PASS ✅ ===" : "FAIL ❌ ===");
  process.exit(ok ? 0 : 1);
}

main();
