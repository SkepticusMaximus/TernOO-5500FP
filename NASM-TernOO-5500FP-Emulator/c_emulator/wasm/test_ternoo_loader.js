#!/usr/bin/env node
/*
 * test_ternoo_loader.js — regression for ternoo-loader.js's own TernooCore
 * API (load/run/readOutput), as opposed to test_wasm_parity.js which drives
 * the raw wasm exports directly via node:wasi.
 *
 * Covers a real bug found 08-12-2026: node 18+ has its OWN global fetch()
 * now, so the Sunday-night "typeof fetch === 'function'" node/browser check
 * picked node's fetch and choked on a relative path. Fixed to check for
 * node's own process.versions.node instead.
 *
 * Also covers the new readOutput()/readErrors() capture, added for the
 * client-side compile+run path: SYS_PRINT_CHAR/INT/NL (cpu.c) go straight
 * to putchar/printf, which hits fd_write under WASI -- that's the only way
 * a compiled FlowCode design's variable trailer (compile_to_t5asm's "print
 * every var at HALT" block) becomes readable from JS.
 */
const fs = require("fs");
const path = require("path");
const { TernooCore } = require("./ternoo-loader.js");

const HERE = __dirname;
const fixtures = JSON.parse(fs.readFileSync(path.join(HERE, "fixtures.json"), "utf8"));

let ok = true;
function chk(name, cond, extra) {
  ok = ok && !!cond;
  console.log((cond ? "PASS" : "FAIL") + "  " + name + (extra ? "  " + extra : ""));
}

async function main() {
  // TernooCore.load() reading a relative path under plain node -- the
  // exact call that threw ERR_INVALID_URL before the node/browser fix.
  const core = await TernooCore.load(path.join(HERE, "ternoo.wasm"));
  chk("TernooCore.load() resolves under plain node (relative-path regression)",
      !!core && !!core.memory);

  for (const f of fixtures) {
    core.reset();
    core.loadProgram(f.words);
    core.run();
    const got = core.readReg(f.reg);
    chk(`${f.name}: TernooCore matches the expected constant`,
        got === BigInt(f.expected), `got=${got} expected=${f.expected}`);
  }

  // A tiny program printing "x=5\n" via SYS_PRINT_CHAR/NL (syscalls 3/6) --
  // the same primitive compile_to_t5asm's "print every var at HALT"
  // trailer uses for every live FlowCode variable. Assembled via the
  // module's OWN assembler (core.assemble()), not hand-encoded words, so
  // this test stays independent of the Python compiler entirely.
  core.reset();
  core.clearOutput();
  chk("readOutput() starts empty after clearOutput()", core.readOutput() === "");
  const printSrc = [
    "LI R1, 3", "LI R2, 120", "SYSCALL",   // 'x'
    "LI R1, 3", "LI R2, 61",  "SYSCALL",   // '='
    "LI R1, 3", "LI R2, 53",  "SYSCALL",   // '5'
    "LI R1, 6", "SYSCALL",                 // newline
    "HALT",
  ].join("\n");
  const printWords = core.assemble(printSrc);
  chk("assemble() compiled the print program", Array.isArray(printWords) && printWords.length > 0);
  core.reset();
  core.clearOutput();
  core.loadProgram(printWords);
  core.run();
  chk("readOutput() captured the printed line", core.readOutput() === "x=5\n",
      JSON.stringify(core.readOutput()));

  console.log("\n=== TERNOO-LOADER:", ok ? "PASS ✅ ===" : "FAIL ❌ ===");
  process.exit(ok ? 0 : 1);
}

main().catch(e => { console.error(e); process.exit(1); });
