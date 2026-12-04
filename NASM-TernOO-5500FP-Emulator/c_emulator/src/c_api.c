/*
 * c_api.c — the seven-symbol ternoo_* ABI over the C core, matching the
 * NASM bin/libternoo.so surface exactly, so ternoo_bridge.py can drive
 * EITHER core interchangeably — the captain's redundancy doctrine at the
 * ABI level. Additive extras the NASM side lacks: ternoo_asm (text ->
 * encoded words in the C core's OWN dialect — the cores are one
 * architecture, two instruction dialects; words do not interchange) and
 * ternoo_cycles (emulated-cycle count of the last run).
 *
 * g176 (05/12/2026): ternoo_load/ternoo_step/ternoo_scratch/ternoo_halted
 * added, the same kind of additive extra — nothing above changes. They
 * exist so a WASM build's JS loader can load a program, step it, and run
 * it, without needing a host filesystem: a program arrives as bytes
 * written into the scratch buffer (ternoo_scratch() returns its address
 * in the module's own linear memory, which JS writes into directly — no
 * malloc, no libc dependency beyond what cpu.c already needs), then
 * ternoo_load() copies it into the running CPU's memory.
 */
#include "cpu.h"

int assemble(const char *source, int64_t *program, int max_words,
             int64_t start_addr);

#define TERNOO_MEM_WORDS 65536
#define TERNOO_SCRATCH_WORDS 65536
static cpu_t *g_cpu = NULL;
static int64_t g_scratch[TERNOO_SCRATCH_WORDS];

void ternoo_init(void)
{
    if (!g_cpu)
        g_cpu = cpu_create(TERNOO_MEM_WORDS);
}

void ternoo_reset(void)
{
    if (g_cpu)
        cpu_destroy(g_cpu);
    g_cpu = cpu_create(TERNOO_MEM_WORDS);
}

void ternoo_run(void)
{
    if (g_cpu)
        cpu_run(g_cpu);
}

uint64_t ternoo_read_reg(int reg)
{
    if (!g_cpu || reg < 0 || reg >= NUM_REGISTERS)
        return 0;
    return (uint64_t)g_cpu->reg[reg];
}

void ternoo_write_reg(int reg, uint64_t val)
{
    if (g_cpu && reg > 0 && reg < NUM_REGISTERS)
        g_cpu->reg[reg] = (int64_t)val;
}

void ternoo_mem_write(uint64_t addr, uint64_t val)
{
    if (g_cpu && addr < TERNOO_MEM_WORDS)
        g_cpu->mem[addr] = (int64_t)val;
}

uint64_t ternoo_mem_read(uint64_t addr)
{
    if (!g_cpu || addr >= TERNOO_MEM_WORDS)
        return 0;
    return (uint64_t)g_cpu->mem[addr];
}

uint64_t ternoo_cycles(void)
{
    return g_cpu ? g_cpu->cycle_count : 0;
}

int ternoo_asm(const char *source, int64_t *out_words, int max_words)
{
    return assemble(source, out_words, max_words, 0);
}

/* ---- g176 additive extras: load/step, no host filesystem ----------------- */

int64_t *ternoo_scratch(void)
{
    return g_scratch;
}

int ternoo_scratch_words(void)
{
    return TERNOO_SCRATCH_WORDS;
}

/* Copy `len` words out of the scratch buffer into the running CPU's memory
 * at start_addr, then set PC there. Returns 0 on success, -1 if len doesn't
 * fit the scratch buffer or the target CPU memory. */
int ternoo_load(int len, int64_t start_addr)
{
    if (!g_cpu || len < 0 || (uint32_t)len > TERNOO_SCRATCH_WORDS)
        return -1;
    if (start_addr < 0 || (uint64_t)start_addr + (uint32_t)len > g_cpu->mem_size)
        return -1;
    cpu_load_program(g_cpu, g_scratch, (uint32_t)len, start_addr);
    return 0;
}

void ternoo_step(void)
{
    if (g_cpu)
        cpu_step(g_cpu);
}

int ternoo_halted(void)
{
    return g_cpu ? g_cpu->halted : 1;
}
