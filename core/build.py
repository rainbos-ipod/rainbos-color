#!/usr/bin/env python3
"""Builds the RainbOS Color core into a patch file for the installer.

    python3 core/build.py [--stock Firmware-11.4.2.1] [--version 0.1] [--out build/core]

Compiles core.c, eq.c, list.c, now_playing.c, crash.c, audio.c, hooks.S, eqfast.S and crash.S for the ARM7TDMI in
ARM state with Apple's clang, links them at 0x523520, right after Apple's RetailOS 1.2.1 image, with ld.lld against
the symbol file sdk/apple.ld, refuses any instruction the ARM7TDMI cannot run, and writes `rainbos-core.json`: the
linked core appended to osos, and a `bl` or `b` into it at each hook site. Each hook site's write carries the SHA-256
of the stock instruction it replaces, which the installer checks before writing. It also fixes Apple's bugs as
RainbOS 4G's core does (ticket 0235): it rewrites two shuffle bugs, the WAV early stop and four audiobook limits in
place, branches over three of Apple's list functions to trim the Now Playing list's order caches, and replaces
Apple's EQ code in fast RAM, each write carrying the SHA-256 of the stock bytes it replaces. With --stock, the build
also checks those bytes against the stock binary itself.

The About screen's Version row reads "RainbOS <version>" in place of Apple's 1.2.1, as on every model; the model's
name is in the release's manifest. rainbos-tools' release.py passes the release's version with --version; a
developer build without it reads "RainbOS dev".
The version is part of the core, so cores built with different versions differ.
"""

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import MODEL, REPO, SDK  # noqa: E402, puts rainbos-tools on sys.path
from models import model  # noqa: E402
from toolchain import CFLAGS, check_instructions, run, symbols  # noqa: E402

BASE = 0x523520
# osos may grow to here, where Apple's statics begin.
CEILING = 0x530000
# Apple's Firmware-11.4.2.1, from the model table in rainbos-tools: its SHA-256, as in the installer's model entry,
# and where Apple's code image is in it (image offset 0 is file offset 0x4600).
STOCK_SHA256 = model(MODEL).stock_sha256
STOCK_IMAGE_AT = model(MODEL).image_at
STOCK_IMAGE_LEN = model(MODEL).image_len

# Each hook site: image offset, the stock instruction there, the stub, and how the site enters it. A `bl` stub
# runs the instruction it replaces and returns after the site; a `b` stub replaces the path from the site on.
HOOKS = [
    (0x0F7EA0, 0xE1A04000, "hook_boot", "bl"),    # mov r4, r0: the database parse driver, after its push
    (0x0D277C, 0xE28D0064, "hook_import", "bl"),  # add r0, sp, #0x64: the importer's normal exit
    (0x086E20, 0xE5954020, "hook_event", "bl"),   # ldr r4, [r5, #0x20]: the interface task's event loop
    (0x0A9DB8, 0xE3A01360, "hook_lookup", "b"),   # mov r1, #0x80000001: the global lookup's not-found exit
    (0x07DCAC, 0xE59D0004, "hook_resource", "bl"),  # ldr r0, [sp, #4]: the resource lookup's exit
    (0x13D054, 0xE3A00001, "hook_eq_precut", "bl"),  # mov r0, #1: the EQ loader, before it marks the block ready
    (0x07F720, 0xE3A020FF, "hook_about_version", "bl"),  # mov r2, #0xff: About's version text has been formatted
    (0x150C38, 0xE1A04000, "hook_dsp_out", "bl"),  # mov r4, r0: the DSP chain has run the EQ on an output slot
    (0x0D8AD8, 0xE92D4008, "hook_unmount", "b"),  # push {r3, lr}: disk mode is about to unmount the data volume
    (0x10AC14, 0xE1A04000, "hook_artists_recount", "bl"),  # mov r4, r0: Apple's Artists count, after its push
    (0x0CC57C, 0xE92D40FE, "hook_hold", "b"),  # push {r1-r7, lr}: Apple's hold-Select add, which opens Options
    # bl 0xff464: Apple's heap is about to get its region; core_heap_region ends it where the core's .bss begins.
    (0x09F1FC, 0xEB018098, "core_heap_region", "bl"),
    # Apple's exception vectors, on both cores (ticket 0098, crash.S): each `b` to Apple's handler, which reboots on
    # the CPU and stops the COP, becomes a `b` to the crash screen's entry.
    (0x000004, 0xEA000066, "crash_undef", "b"),     # b 0x1a4: undefined instruction
    (0x00000C, 0xEA00006A, "crash_prefetch", "b"),  # b 0x1bc: prefetch abort
    (0x000010, 0xEA00006F, "crash_data", "b"),      # b 0x1d4: data abort
]
# What the About screen calls a core built without a release's version.
DEV_VERSION = "dev"
VERSION_RE = re.compile(r"[0-9A-Za-z.\-]{1,4}")


# --- Shuffle fixes (ticket 0083, ported by ticket 0235) ---
# Apple's shuffle bugs that iPodFirm's Shuffle Fixes names, rewritten in place in Apple's code, as on the 4G. 1.2.1's
# album shuffle 0x44f0c, its random index 0xc078c and the generator 0xcf698 are 3.1.1's 0x4b5cc, 0xa6e28 and 0xb491c
# word for word apart from addresses (docs/research/4g-color-core-address-map.md), so both bugs are there. Each
# entry: image offset, the SHA-256 of the stock bytes it replaces, and the new instructions, with branches given as
# (mnemonic, target) and encoded here. rainbos-4g's docs/research/album-shuffle.md has the findings.
SHUFFLE_FIXES = [
    # Bug 3: the album shuffle's inner loop, 0x451c4 to 0x451f8, swaps work[k] with work[j] where j counts from
    # the album's start. It now swaps with work[start + j], as on the 4G. r8 is start, sl the album's end, r7 k,
    # r5 the work list; 0xc078c keeps r8.
    (0x451C4, "38e56056e5e5e114eaf8001eb4eeec36facfe8bf276c3e6b7cfe4da35caa2bfe", [
        0xE1A0700A,          # mov r7, sl
        0xE0470008,          # sub r0, r7, r8
        0xE2800001,          # add r0, r0, #1
        ("bl", 0xC078C),     # j in 0 .. k - start
        0xE0800008,          # add r0, r0, r8: j += start
        0xE0852107,          # add r2, r5, r7, lsl #2
        0xE0851100,          # add r1, r5, r0, lsl #2
        0xE5923010,          # ldr r3, [r2, #0x10]
        0xE5910010,          # ldr r0, [r1, #0x10]
        0xE5813010,          # str r3, [r1, #0x10]
        0xE5820010,          # str r0, [r2, #0x10]
        0xE2477001,          # sub r7, r7, #1
        0xE1570008,          # cmp r7, r8
        ("bhi", 0x451C8),
    ]),
    # Bug 2: the random index 0xc078c seeds its state once per boot with the timer read 0xa9158 (a `b` to 0x5e8),
    # and a seed of 0, 0x7fffffff or 0x80000001 stops the generator at 0x7fffffff, so every index is n. The state
    # itself now marks that it is seeded, at 0x105b21ec, and the seed becomes 1 to 0x40000000. Stock kept a flag at
    # 0x105b21f0; r4 is 0x105b21e8.
    (0xC0798, "02f7159c9309190ffb0005dc2fe7505891f680261ae7e68a31ddbf07e3b18635", [
        0xE5940004,          # ldr r0, [r4, #4]: the state
        0xE3500000,          # cmp r0, #0
        ("bne", 0xC07B4),
        ("bl", 0xA9158),     # the seed
        0xE3C00103,          # bic r0, r0, #0xc0000000
        0xE2800001,          # add r0, r0, #1
        0xE5840004,          # str r0, [r4, #4]
    ]),
]


BRANCH_OPCODES = {"b": 0xEA, "bl": 0xEB, "bne": 0x1A, "bhi": 0x8A}


def shuffle_fix_bytes(site, words):
    out = b""
    for i, w in enumerate(words):
        if isinstance(w, tuple):
            mnemonic, target = w
            w = (BRANCH_OPCODES[mnemonic] << 24) | (branch(site + 4 * i, target, False) & 0xFFFFFF)
        out += struct.pack("<I", w)
    return out
# --- end of shuffle fixes ---


# --- WAV fix (ticket 0077, ported by ticket 0235) ---
# Apple's WAV decoder 0x49f64, 3.1.1's 0x4f05c, computes the bytes left as the data's end minus the position plus
# one slot (r5, 4,608 bytes), so it stops a slot early and every WAV track loses its last 1,152 frames. The add
# becomes `mov r0, r0`, as on the 4G; each entry as in SHUFFLE_FIXES.
WAV_FIXES = [
    (0x49FA4, "5889f68424af12f42bc1285bcd6fc3725fcbb0380bd06adaac76133ab6a55b5f", [
        0xE1A00000,          # mov r0, r0, was add r0, r0, r5
    ]),
]
# --- end of WAV fix ---


# --- IDE DMA 16-byte alignment fix (tickets 0293, 0295) ---
# PP5020 IDE DMA requires 16-byte-aligned buffers, but IdeBlockDevice::read and ::write only check `tst r0, #3`
# before using DMA instead of their built-in PIO fallback. On HFS+, HfsFile's 512-byte sector buffer is only
# 4-byte aligned, so IDE DMA leaves unaligned 4-12 byte heads or tails unwritten. Changing `tst r0, #3` to
# `tst r0, #15` routes unaligned transfers through PIO while keeping 16-byte-aligned transfers on DMA.
IDE_DMA_FIXES = [
    (0xD56A0, "520fa62c59f7af6bd4396343be7d2798a2a10bac2a2db5f92a8e38338f7fcae4", [
        0xE310000F,          # tst r0, #15, was tst r0, #3 (IdeBlockDevice::read)
    ]),
    (0x11501C, "520fa62c59f7af6bd4396343be7d2798a2a10bac2a2db5f92a8e38338f7fcae4", [
        0xE310000F,          # tst r0, #15, was tst r0, #3 (IdeBlockDevice::write)
    ]),
]
# --- end of IDE DMA fix ---


# --- Long audiobook fixes (ticket 0071, ported by ticket 0235) ---
# Apple's limits on long audiobooks that ticket 0052 measured on 3.1.1 (rainbos-4g's
# docs/research/audiobook-limits-measured.md); 1.2.1 has all four, in code that matches 3.1.1's but for addresses.
# Each entry as in SHUFFLE_FIXES, except that a branch's target may also be the name of a routine in hooks.S's
# audiobook block, resolved from the link. The fifth fix, to the cached read at a file's end, is redone on 1.2.1's
# rewritten read.
UNCACHED = 0x10000000
AUDIOBOOK_FIXES = [
    # A version 1 mdhd: the MP4 parser's mdhd case refuses any version but 0. Its branch to the refusal at 0x17c3ec
    # now goes to ab_mdhd_version, which reads version 1 and refuses the rest.
    (0x17C380, "bdc142555128920a1210c16ea4c520cb1c3aa9b1bdea8c936777c90371ca4de1", [
        ("bne", "ab_mdhd_version"),
    ]),
    # Positions after a seek: the AAC player's seek, copied to 0x40006cfc from 0x51e204, and its skip, copied to
    # 0x40006610, turn the frame back into ms through the frame's duration truncated to 10 µs. Both now compute
    # frame * 1,024,000 / rate; r4 is the player's + 0x2000 and + 0x2ce4 holds the sample rate, as on 3.1.1.
    (0x51E238, "58443b7430f3b592c0bdd4be7f0e90066f0c1ffd3be0bd2c96eb2bada7280da2", [
        0xE3A00AFA,          # mov r0, #0xfa000, was ldr r0, [r4, #0xd0c]
    ]),
    (0x51E244, "b02e15a373d6eb66eb848c26d8dcf523a90019753eb11054712602f73cbda21a", [
        0xE5942CE4,          # ldr r2, [r4, #0xce4]: the divisor's low word, the rate, was add r2, pc, #0x20
        0xE3A03000,          # mov r3, #0: its high word, was ldm r2, {r2, r3}, which loaded {100, 0}
    ]),
    (0x51DB18, "58443b7430f3b592c0bdd4be7f0e90066f0c1ffd3be0bd2c96eb2bada7280da2", [
        0xE3A00AFA,          # mov r0, #0xfa000, was ldr r0, [r4, #0xd0c]
    ]),
    (0x51DB20, "f8f250383665cf5568f11c6b4d0720a756af6fae47d975bf7e7e9e7ede6d0a7f", [
        0xE5942CE4,          # ldr r2, [r4, #0xce4], was add r2, pc, #0x250
        0xE3A03000,          # mov r3, #0, was ldm r2, {r2, r3}
    ]),
    # Chapter times: the chapter reader 0x150638 divides each chapter's duration by timescale / 1000 in integers.
    # ab_chapter_ms computes duration * 1000 / timescale; the rest of the stock conversion, through 0x150724, is
    # skipped.
    (0x150708, "4165d1f063bc09b4607bbc276dfe3838d41516b674391aedb0b2fe06d1488454", [
        ("bl", "ab_chapter_ms"),  # was mov r0, #1000
        ("b", 0x150728),          # was ldr r1, [r5, #0x14]; on to add r7, r7, r0
    ]),
    # Chapters past the 127th: the parser's table (0x146bade4 + 0x20), the track's (0x146b1b00) and the player's
    # (0x1054eac0), each capped at 127 or 128 entries. Each table is now one of AB_CHAPTERS + 1 starts in hooks.S
    # and each cap AB_CHAPTERS, 1024. The sites are 3.1.1's, matched one for one; the player's getter 0x1043a8 loads
    # its table from the literal at 0x10447c. ("addr", name) is a routine's or table's address, through the
    # window at 0x10000000, where the core's .bss already is.
    (0x150694, "7ccab672383ca872530193ca292172e472d265d0e3dc43c2865988634c859061", [
        ("bl", "ab_chapter_store0"),  # was str r7, [r5, #0x20]: the first start, 0
    ]),
    (0x1506E8, "77ac5055a5da1362e626a87a0cc3294588b16f3bf2963e5b6f87412e5c9ad448", [
        0xE3510B01,          # cmp r1, #1024, was #127
    ]),
    (0x1506F4, "90088d3e087464fde9ede8355aa47dec6c3055193027403ac7d660a2ca01e6b6", [
        0xC2668B01,          # rsbgt r8, r6, #1024, was #127
    ]),
    (0x150730, "6fdb30665a1df4da90e17e7edd0fd5711503aaff52bb7510db985fa889ab6e95", [
        ("bl", "ab_chapter_store"),  # was add r0, r5, r0, lsl #2: r0 is the index
        0xE1A00000,          # mov r0, r0, was str r7, [r0, #0x20]
    ]),
    (0x13D160, "41155ab06f4c06851335c4f7a2e38d6c1a5fc7ad518c5d7dc2857a60baba1acd", [
        ("b", "ab_chapter_copy"),  # was mov r1, #0, the copy's loop from the parser's object
    ]),
    (0x17696C, "122f0a47ac1adce5f5b9b6d8c6b39a9ffa4258ead882ff7d55e976480928dcb8", [
        0xE3A02B01,          # mov r2, #1024, was #127
    ]),
    (0x176990, "46c20d79fec68e77603eca0a6dc80d276e9e467c9c6ce3ed2b7cb7dabbed35c8", [
        ("addr", "ab_chapters"),  # was 0x146b1b00
    ]),
    (0x104444, "e4a270fe7f39435e9cc018c0f9e9b678144f7175bce190fa1f730284e77ce45f", [
        0xE3540B01,          # cmp r4, #1024, was #128
        0x83A04B01,          # movhi r4, #1024, was #128
    ]),
    (0x10447C, "0d0637aae9acec099f715666362c69085c6b24f2f0b0242d07ab91dea6e9cc8f", [
        ("addr", "ab_player_chapters"),  # was 0x1054eac0
    ]),
    # The last partial 32 KiB block of a file: 1.2.1's cached file read 0xd2c60, rewritten from 3.1.1's 0x57adc
    # around the position getter 0x79b58, still copies any request that reaches the end of the file from the cache,
    # whether the cache holds it or not. Resumed a minute before the end, the 26 h and 28 h 44.1 kHz stereo books do
    # not start and the others stop early, on stock 1.2.1 as on 3.1.1 (test_audiobooks.py). ab_cache_read reads such
    # a request from the disk unless the cache is filled to the end.
    (0x0D2DC4, "fc19b7ef24fe5d9c5ad36bec564b4167e54a120199f9f9ae11308e8880a539f2", [
        ("b", "ab_cache_read"),  # was mov r0, r4, the start of the test of a request that reaches the end
    ]),
]


def audiobook_fix_bytes(site, words, syms):
    out = []
    for w in words:
        if isinstance(w, tuple) and w[0] == "addr":
            w = syms[w[1]] | UNCACHED
        elif isinstance(w, tuple) and isinstance(w[1], str):
            w = (w[0], syms[w[1]])
        out.append(w)
    return shuffle_fix_bytes(site, out)
# --- end of long audiobook fixes ---


# --- Now Playing list fix (ticket 0095, ported by ticket 0235) ---
# Apple keeps five order caches of 4 bytes a track for the playing list, and on a list of songs two are copies of a
# third (rainbos-4g's docs/research/now-playing-list-memory.md). 1.2.1's three list functions are 3.1.1's word for
# word but for addresses, with the list object's fields at the same offsets. A branch over the first instruction
# of each goes to now_playing.c. Each entry as in AUDIOBOOK_FIXES.
NOW_PLAYING_FIXES = [
    (0x0795CC, "a71b7f89ad007ee11e8d553af7f3ab40b60d3cb7914bbfcb70c3359fdc194574", [
        ("b", "np_position"),     # was push {r0, r1, r2, r4, r5, r6, r7, lr}: entry to position
    ]),
    (0x0673F0, "d3a0a7b5188b655d3bd73651fd8fe1d86f95e180d026bf920cbeedd86bc3b342", [
        ("b", "np_find_id"),      # was push {r3, r4, r5, lr}: ID to entry
    ]),
    (0x02DE14, "e506f1b7eb5c3563131ed686a9d777e4e9c799db0c7793becade44d0afd6048c", [
        ("b", "np_build_order"),  # was push {r4, r5, r6, r7, r8, lr}, which np_build_order_stock runs
    ]),
]
NOW_PLAYING_ROUTINES = ["np_position", "np_find_id", "np_build_order"]
NOW_PLAYING_DISPLACED = ("np_build_order_stock", 0xE92D41F0)
# --- end of Now Playing list fix ---


# --- Fast EQ (ticket 0069, ported by ticket 0235) ---
# Apple's EQ veneer 0xf558 jumps to its fast-RAM EQ 0x400008b0 through the literal at 0xf55c; the literal becomes
# eq.c's core_eq_run. eqfast.S's two blocks of filter passes replace Apple's EQ code where the boot copies it to
# fast RAM, from the image's block at 0x5084a8: the stage and both scaling passes, 0x40000314 to 0x400004bc, and
# the entry, 0x400008b0 to 0x40000990, the rest of each padded with zeros. 1.2.1's EQ code is 3.1.1's moved 0x120
# lower in fast RAM, with its EQ block at 0x40000f98. Each entry: image offset, its fast-RAM address, the length
# replaced, the SHA-256 of the stock bytes there, and the block's symbol.
FAST_EQ_VENEER = (0xF55C, 0x400008B0, "9561cde0e1ff0b01923012684e58044928618b84eb4e620ecf0eb4c348c27a91")
FAST_EQ_IRAM = [
    (0x5087BC, 0x40000314, 0x1A8, "9b80f88adc7e0526c3ac066a19c3a77de787ff042177132e931e2a1c7306e2f3", "eqfast_a"),
    (0x508D58, 0x400008B0, 0xE0, "403e5938d0afe8f502d872bbf0ef77b9d7ee6d3d95b66a5b4d0dd67034085f74", "eqfast_b"),
]
FAST_EQ_IRAM_OFFSETS = [site for site, *_ in FAST_EQ_IRAM]
FAST_EQ_OFFSETS = [FAST_EQ_VENEER[0], *FAST_EQ_IRAM_OFFSETS]


def fast_eq_writes(blob, syms, stock):
    site, old, stock_sha256 = FAST_EQ_VENEER
    if stock is not None and struct.unpack_from("<I", stock, site)[0] != old:
        sys.exit(f"the stock binary does not hold the EQ veneer's {old:#x} at {site:#x}")
    writes = [{"image": "osos", "offset": f"{site:#x}", "data": struct.pack("<I", syms["core_eq_run"]).hex(),
               "expect_sha256": stock_sha256}]
    for site, iram, n, stock_sha256, name in FAST_EQ_IRAM:
        code = blob[syms[name] - BASE:syms[name + "_end"] - BASE]
        if len(code) > n:
            sys.exit(f"{name} is {len(code)} bytes; Apple's EQ code at {iram:#x} holds {n}")
        if stock is not None and hashlib.sha256(stock[site:site + n]).hexdigest() != stock_sha256:
            sys.exit(f"the stock binary does not hold Apple's EQ code at {site:#x}")
        writes.append({"image": "osos", "offset": f"{site:#x}", "data": code.ljust(n, b"\0").hex(),
                       "expect_sha256": stock_sha256})
    return writes
# --- end of fast EQ ---


def branch(site, target, link):
    off = (target - (site + 8)) >> 2
    if not -(1 << 23) <= off < (1 << 23):
        sys.exit(f"{target:#x} is out of branch range from {site:#x}")
    return (0xEB000000 if link else 0xEA000000) | (off & 0xFFFFFF)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stock", type=Path, help="Apple's Firmware-11.4.2.1, to check the hook sites against")
    ap.add_argument("--version", default=DEV_VERSION,
                    help=f"the release's version, which About shows; {DEV_VERSION!r} when not a release")
    ap.add_argument("--out", type=Path, default=REPO / "build" / "core")
    a = ap.parse_args()
    if not VERSION_RE.fullmatch(a.version):
        sys.exit(f"--version {a.version!r}: up to 4 letters, digits, dots and hyphens, so the About row keeps its label whole")
    out = a.out
    out.mkdir(parents=True, exist_ok=True)

    run(["clang", *CFLAGS, "-I", SDK, f'-DRAINBOS_VERSION="{a.version}"', "-c", HERE / "core.c", "-o", out / "core.o"])
    run(["clang", *CFLAGS, "-c", HERE / "eq.c", "-o", out / "eq.o"])
    run(["clang", *CFLAGS, "-I", SDK, "-c", HERE / "list.c", "-o", out / "list.o"])
    run(["clang", *CFLAGS, "-c", HERE / "now_playing.c", "-o", out / "now_playing.o"])
    run(["clang", *CFLAGS, "-I", SDK, "-c", HERE / "audio.c", "-o", out / "audio.o"])
    run(["clang", *CFLAGS, "-I", SDK, f'-DRAINBOS_VERSION="{a.version}"', "-c", HERE / "crash.c", "-o", out / "crash.o"])
    run(["clang", "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-c", HERE / "crash.S", "-o", out / "crash_s.o"])
    run(["clang", "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-c", HERE / "hooks.S", "-o", out / "hooks.o"])
    run(["clang", "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-c", HERE / "eqfast.S", "-o",
         out / "eqfast.o"])
    elf = out / "core.elf"
    run(["ld.lld", "-T", HERE / "core.ld", "-L", SDK, "--gc-sections", "-Map", out / "core.map",
         "-e", "hook_boot", *(f"--undefined={stub}" for _, _, stub, _ in HOOKS), "--undefined=core_eq_run",
         *(f"--undefined={name}" for name in NOW_PLAYING_ROUTINES),
         "-o", elf, out / "hooks.o", out / "core.o", out / "eq.o", out / "eqfast.o", out / "list.o",
         out / "now_playing.o", out / "crash.o", out / "crash_s.o", out / "audio.o"])
    syms = symbols(elf)
    check_instructions(elf, syms)

    blob_path = out / "core.bin"
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", "-j", ".rodata", "-j", ".data", elf, blob_path])
    # objcopy stops at the last loaded byte; the link's end includes the alignment after it.
    blob = blob_path.read_bytes()
    blob += bytes(syms["__image_end"] - BASE - len(blob))
    if syms["__image_start"] != BASE or len(blob) != syms["__image_end"] - BASE:
        sys.exit(f"the image is {len(blob):#x} bytes but the link says {syms['__image_end'] - BASE:#x}")

    stock = None
    if a.stock:
        raw = a.stock.read_bytes()
        if hashlib.sha256(raw).hexdigest() != STOCK_SHA256:
            sys.exit(f"{a.stock} is not Apple's Firmware-11.4.2.1")
        stock = raw[STOCK_IMAGE_AT:STOCK_IMAGE_AT + STOCK_IMAGE_LEN]

    writes = [{"image": "osos", "offset": f"{BASE:#x}", "data": blob.hex(), "expect": "new"}]
    for site, expected, stub, how in HOOKS:
        if f"{stub}_displaced" in syms:
            at = syms[f"{stub}_displaced"] - BASE
            (displaced,) = struct.unpack_from("<I", blob, at)
            if displaced != expected:
                sys.exit(f"{stub} runs {displaced:#010x} in place of the {expected:#010x} it replaces at {site:#x}")
        old = struct.pack("<I", expected)
        if stock is not None and stock[site:site + 4] != old:
            sys.exit(f"the stock binary does not hold {expected:#010x} at {site:#x}")
        writes.append({
            "image": "osos",
            "offset": f"{site:#x}",
            "data": struct.pack("<I", branch(site, syms[stub], how == "bl")).hex(),
            "expect_sha256": hashlib.sha256(old).hexdigest(),
        })
    for site, stock_sha256, words in SHUFFLE_FIXES + WAV_FIXES + IDE_DMA_FIXES:
        data = shuffle_fix_bytes(site, words)
        if stock is not None and hashlib.sha256(stock[site:site + len(data)]).hexdigest() != stock_sha256:
            sys.exit(f"the stock binary does not hold the code the fix at {site:#x} replaces")
        writes.append({"image": "osos", "offset": f"{site:#x}", "data": data.hex(), "expect_sha256": stock_sha256})
    for site, stock_sha256, words in AUDIOBOOK_FIXES:
        data = audiobook_fix_bytes(site, words, syms)
        if stock is not None and hashlib.sha256(stock[site:site + len(data)]).hexdigest() != stock_sha256:
            sys.exit(f"the stock binary does not hold the code the audiobook fix at {site:#x} replaces")
        writes.append({"image": "osos", "offset": f"{site:#x}", "data": data.hex(), "expect_sha256": stock_sha256})
    name, expected = NOW_PLAYING_DISPLACED
    (displaced,) = struct.unpack_from("<I", blob, syms[name] - BASE)
    if displaced != expected:
        sys.exit(f"{name} runs {displaced:#010x} in place of the {expected:#010x} it replaces")
    for site, stock_sha256, words in NOW_PLAYING_FIXES:
        data = audiobook_fix_bytes(site, words, syms)
        if stock is not None and hashlib.sha256(stock[site:site + len(data)]).hexdigest() != stock_sha256:
            sys.exit(f"the stock binary does not hold the code the Now Playing list fix at {site:#x} replaces")
        writes.append({"image": "osos", "offset": f"{site:#x}", "data": data.hex(), "expect_sha256": stock_sha256})
    writes += fast_eq_writes(blob, syms, stock)

    patch = {
        "format": 1,
        "name": "RainbOS Color core",
        "description": "Safe-boot check, heap report in RainbOS\\heap.txt, the extension loader, which loads "
                       "RainbOS\\ext\\*.rbx and logs to RainbOS\\load.txt, extension strings and menu items, "
                       "audio stages, the unmount notice, the crash screen, two shuffle fixes, an EQ pre-cut that "
                       "stops the presets clipping, a faster EQ with Apple's output, a WAV fix that plays each WAV "
                       "track's last 1,152 frames, fixes for long audiobooks: version 1 mdhd, exact seek positions, "
                       "chapter times at any timescale and up to 1,024 chapters, a Now Playing list that costs 20 "
                       "bytes a track less, an IDE DMA 16-byte alignment fix, and About's Version row reading "
                       f"\"RainbOS {a.version}\" on the 4G Color's RetailOS 1.2.1 (tickets 0234, 0235 and 0295).",
        "stock_sha256": STOCK_SHA256,
        "writes": writes,
    }
    (out / "rainbos-core.json").write_text(json.dumps(patch, indent=2) + "\n")
    print(f"core: {len(blob)} bytes at {BASE:#x}..{BASE + len(blob):#x}, .noinit to {syms['__noinit_end']:#x} of "
          f"{CEILING:#x}, .bss {syms['__bss_end'] - syms['__bss_start']} bytes at {syms['__bss_start']:#x}")
    print(f"osos grows by {BASE + len(blob) - STOCK_IMAGE_LEN} bytes; hooks: "
          + ", ".join(f"{site:#x} -> {stub} {syms[stub]:#x}" for site, _, stub, _ in HOOKS))
    print(f"wrote {out / 'rainbos-core.json'}")


if __name__ == "__main__":
    main()
