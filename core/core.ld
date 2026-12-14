/* Places the RainbOS Color core. Its code runs at its image offsets through the alias at 0, in the RAM after Apple's
 * image: the loaded part ends at __image_end, is appended to osos, and must end by 0x530000, where Apple's statics
 * begin, which leaves it 51,948 bytes. That room holds the code but not the core's working memory, so .bss lives at
 * the top of SDRAM instead, from __core_ram_start to 0x12000000 through the window at 0x10000000 (code at 0 and
 * data at 0x10000000 are the same SDRAM). core_heap_region (hooks.S) ends Apple's heap below it as 1.2.1 sets the
 * heap up, and the first hook to run zeroes it, because nothing else does. .noinit, the crash record's copy, stays
 * after the image, where nothing of Apple's writes and a warm reset leaves it. */

INCLUDE apple.ld

ENTRY(hook_boot)

/* The top of SDRAM the core takes from Apple's heap: 96 KiB of the 32 MiB. */
__core_ram_start = 0x11fe8000;
__core_ram_end = 0x12000000;

SECTIONS
{
    . = 0x523520;
    __image_start = .;
    .text : { *(.text.hooks) *(.text .text.*) }
    .rodata : { *(.rodata .rodata.*) }
    .data : { *(.data .data.*) }
    . = ALIGN(4);
    __image_end = .;
    /* What must survive a warm reset: nothing zeroes it, so the crash record (crash.c) checks itself. */
    .noinit (NOLOAD) : { *(.noinit) . = ALIGN(8); __noinit_end = .; }
    ASSERT(__noinit_end <= 0x530000, "the core runs into Apple's statics at 0x530000")
    .bss __core_ram_start (NOLOAD) : { __bss_start = .; *(.bss .bss.* COMMON) . = ALIGN(8); __bss_end = .; }
    ASSERT(__bss_end <= __core_ram_end, "the core's .bss runs past the end of SDRAM")
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.attributes) *(.comment) }
}
