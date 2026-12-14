@ The RainbOS Color core's hook stubs, at their sites in RetailOS 1.2.1 (docs/research/4g-color-core-address-map.md
@ gives each site's 3.1.1 address). Each Apple site holds `bl <stub>` in place of one instruction. A stub saves what C
@ may change, calls the core, restores, runs the instruction the bl replaced, and returns after the site. Each site is
@ chosen so that lr is free there and the replaced instruction does not depend on where it runs.
@
@ The words after each `_displaced` label must equal the stock instruction at the site; build.py checks them.

    .syntax unified
    .arm
    .section .text.hooks, "ax"

.macro HOOK name, func, displaced:vararg
    .global \name
\name:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    bl      \func
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global \name\()_displaced
\name\()_displaced:
    \displaced
    mov     pc, lr
.endm

@ The database parse driver 0xf7e9c (3.1.1's 0xd31b4), after its push: the data volume is mounted, and this task's stack
@ is large. r0 still holds the driver's argument, which core_boot takes.
HOOK hook_boot, core_boot, mov r4, r0

@ The importer's normal exit, after the library is in memory.
HOOK hook_import, core_import, add r0, sp, #0x64

@ The interface task's event loop 0x86df8, after it receives an event: several times a second, in the task that runs the
@ parse driver and most of Apple's file access.
HOOK hook_event, core_event, ldr r4, [r5, #0x20]

@ The output's audio stages (ticket 0107, audio.c). The DSP chain 0x150b84 (3.1.1's 0x115b68), on the CPU's output
@ worker, has run the EQ on the slot: r6 the slot, r0 its length in bytes, as on 3.1.1, whose chain matches 1.2.1's.
@ core_audio(slot, bytes) runs the stages on it in place. The chain pushed lr on entry and its call at 0x150c34 spent
@ it, so it is free.
    .global hook_dsp_out
hook_dsp_out:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    mov     r1, r0
    mov     r0, r6
    bl      core_audio
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_dsp_out_displaced
hook_dsp_out_displaced:
    mov     r4, r0
    mov     pc, lr

@ Disk mode's unmount, 0xd8ad8 (3.1.1's 0xbb7fc), at its first instruction: a computer has set the player's
@ configuration over USB, and 0xd8ad8 is about to unmount the data volume, retrying every millisecond while any file on
@ it is open (ticket 0125). core_unmount tells the extensions that asked, so that each closes its files. On 1.2.1 the
@ retry loop goes back to 0xd8adc, so the hook takes the function's push, which runs once: a `b` replaces it, since lr
@ still holds the caller's return there, and this runs the push and goes on after it.
    .global hook_unmount
hook_unmount:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    bl      core_unmount
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_unmount_displaced
hook_unmount_displaced:
    push    {r3, lr}
    ldr     pc, =0xd8adc
    .ltorg

@ Apple's heap gets its region, 0x9f1d8 (3.1.1's 0x8c518) about to call 0xff464(start, bytes): the RAM from the end of
@ Apple's statics to the end of SDRAM. The core's .bss lives at the top of SDRAM, from __core_ram_start, because the
@ 51,948 bytes between osos and the statics hold the core's code but not its working memory; so the region ends there
@ instead. A `bl` here replaces the call, and this makes it.
    .global core_heap_region
core_heap_region:
    ldr     r2, =__core_ram_start
    add     r3, r0, r1
    cmp     r3, r2
    subhi   r1, r2, r0
    ldr     pc, =0xff464
    .ltorg

@ The resource lookup 0x7dc58 (3.1.1's 0x75584) at its exit, before it loads the result: r5 the type, r6 the ID, and the
@ result at sp + 4, 0 if nothing in the chain answered. core_resource(type, id, &result) may replace the result. The
@ function pushed lr on entry and pops pc, so lr is free here.
    .global hook_resource
hook_resource:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    mov     r0, r5
    mov     r1, r6
    add     r2, sp, #(8 * 4 + 4)
    bl      core_resource
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_resource_displaced
hook_resource_displaced:
    ldr     r0, [sp, #4]
    mov     pc, lr

@ The About screen's version, 0x7f6f8 (3.1.1's 0x7669c), after 0x16b8a8 has formatted Apple's version as a C string at
@ sp + 4, in a buffer of 100 bytes, and before 0x3f59c converts it for the screen (ticket 0115).
@ core_about_version(text) rewrites it. The call to 0x16b8a8 spent lr, so it is free here.
    .global hook_about_version
hook_about_version:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    add     r0, sp, #(8 * 4 + 4)
    bl      core_about_version
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_about_version_displaced
hook_about_version_displaced:
    mov     r2, #0xff
    mov     pc, lr

@ The script engine's global lookup, 0xa9c0c (3.1.1's 0x949d0), at its not-found exit. A `b` replaces the exit's first
@ instruction, so this runs the whole exit: it asks the core for a function object for the ID, and stores that, or nil
@ as the stock exit does, in the caller's slot. Registers as the lookup leaves them: r4 the slot, r5 the found flag, r6
@ 0, and either the untagged ID in r0 with r7 = 1, or the tagged ID in r7 when 0x17305c rejected it.
    .global hook_lookup
hook_lookup:
    cmp     r7, #1
    movne   r0, r7, asr #2
    bl      core_function_object
    movs    r1, r0
    movne   r6, #1
    ldreq   r1, =0x80000001
    mov     r0, r4
    bl      apple_store_ref
    str     r6, [r5]
    mov     r0, #1
    ldmfd   sp!, {r4-r8, pc}
    .ltorg

@ void core_sync_code(void) Commits the CPU's cache to memory and then discards it, so that the next fetch of code the
@ core wrote through the window at 0x10000000 reads what it wrote. The commit does what Apple's flush at 0x68e8c does.
@ The discard is Rockbox's commit_discard_idcache for the PP502x: it points every line's status word at an address
@ nothing uses, marked valid and clean. Interrupts stay off from the commit to the end of the discard, and nothing here
@ writes to memory, so no dirty line is lost.
    .global core_sync_code
core_sync_code:
    mrs     r12, cpsr
    orr     r3, r12, #0xc0
    msr     cpsr_c, r3
    ldr     r0, =0x6000c000
    ldr     r1, [r0]
    tst     r1, #1
    beq     2f
    ldr     r1, =0xf000f044
    ldr     r2, [r1]
    orr     r2, r2, #2
    str     r2, [r1]
1:  ldr     r2, [r0]
    tst     r2, #0x8000
    bne     1b
    ldr     r0, =0xf0004000
    add     r1, r0, #0x2000
    ldr     r2, =0x009fffff
1:  str     r2, [r0], #16
    cmp     r0, r1
    bne     1b
2:  msr     cpsr_c, r12
    mov     pc, lr
    .ltorg

@ The trampoline the loader copies for each extension hook. The site holds `b` to the copy. It saves the registers and
@ the flags, calls the handler with a pointer to r0-r12 and lr, restores them, runs the instruction the site held and
@ returns after the site. The loader fills the three words marked.
    .section .rodata.trampoline, "a"
    .global ext_trampoline, ext_trampoline_end
    .global ext_trampoline_displaced, ext_trampoline_return, ext_trampoline_handler
ext_trampoline:
    stmfd   sp!, {r0-r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    add     r0, sp, #4
    mov     lr, pc
    ldr     pc, ext_trampoline_handler
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r12, lr}
ext_trampoline_displaced:
    .word   0                       @ the site's instruction
    ldr     pc, ext_trampoline_return
ext_trampoline_return:
    .word   0                       @ the site's address plus 4
ext_trampoline_handler:
    .word   0                       @ the handler
ext_trampoline_end:
