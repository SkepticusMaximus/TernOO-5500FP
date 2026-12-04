/*
 * pigart_stub.c — the WASM build's pigart_handle_syscall(), and nothing else.
 *
 * cpu.c's opcode dispatch calls pigart_handle_syscall() for every PIGART render
 * op (OPEN_WINDOW, DRAW_RECT, DIALOG_*, ...); the symbol must exist for cpu.c to
 * link at all. The real implementation (pigart.c) routes to pigart_sdl.c (SDL2)
 * or pigart_ascii.c (terminal timing via struct timespec) -- neither builds for
 * wasm32, and neither is in scope here: g176's acceptance criteria are load/
 * step/run/read-registers-and-memory, nothing about rendering. The web-face
 * swap (wiring this into the existing endpoints) and any Meta4/rendering work
 * are explicitly later bundles.
 *
 * So: a program that issues a PIGART call under this build gets a harmless
 * no-op, not a link failure and not a crash. The NATIVE build is untouched --
 * libternoo_c.so still links the real pigart.c/pigart_ascii.c/pigart_sdl.c, as
 * the Makefile already does. This file is wasm-only.
 */
#include <stdint.h>

int pigart_handle_syscall(int syscall_num, int64_t *regs, int64_t *mem, uint32_t mem_size)
{
    (void)syscall_num;
    (void)regs;
    (void)mem;
    (void)mem_size;
    return 0;
}
