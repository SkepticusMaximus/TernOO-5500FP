#!/bin/sh
# build_wasm.sh — builds wasm/ternoo.wasm from the shared C sources (g176).
#
# Toolchain: clang + wasm-ld + wasi-libc (Ubuntu packages: clang, lld,
# wasi-libc), NOT Emscripten — a much smaller install, and the engine needs
# nothing Emscripten provides (no filesystem, no browser glue baked into the
# module itself; that's the JS loader's job).
#
# Same convention as the native build: the .wasm is a build output, not
# committed (see .gitignore's "never commit built binaries... build with
# make" note for the native 5500fp/libternoo_c.so — this is that same rule
# applied to the wasm target). Run this, then:
#   node test_wasm_parity.js      — criterion 2 (parity with native)
#   python3 -m http.server -d .   — then open test_page.html (criterion 3)
set -e
cd "$(dirname "$0")"
mkdir -p .
SRC=../src
CLANG_FLAGS="--target=wasm32-wasi -isystem /usr/include/wasm32-wasi -O2 -I../include -std=c11"

for f in cpu assembler c_api pigart_stub; do
  clang $CLANG_FLAGS -c "$SRC/$f.c" -o "$f.o"
done

wasm-ld --no-entry \
  --export=ternoo_init --export=ternoo_reset --export=ternoo_run \
  --export=ternoo_read_reg --export=ternoo_write_reg --export=ternoo_mem_write \
  --export=ternoo_mem_read --export=ternoo_cycles --export=ternoo_asm \
  --export=ternoo_scratch --export=ternoo_scratch_words --export=ternoo_load \
  --export=ternoo_step --export=ternoo_halted --export=malloc --export=free \
  -L/usr/lib/wasm32-wasi -lc /usr/lib/wasm32-wasi/crt1-reactor.o \
  cpu.o assembler.o c_api.o pigart_stub.o -o ternoo.wasm

echo "built ternoo.wasm ($(wc -c < ternoo.wasm) bytes)"
