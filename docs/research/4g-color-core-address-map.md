# Research: the RainbOS core's address map on the 4G Color

> **Findings only.** Measured from Apple's restore images with no player attached. Nothing in this file is a design
> decision; how the core is built for several models is ticket 0181's.

> Moved here from rainbos-4g's `docs/research/` in ticket 0234, when this repository was made (decision 10 of
> ticket 0181). Links to the 4G mono's notes point at rainbos-4g.

Ticket: 0178 (map 0170). Session 2026-12-13, read-only. It follows [the 4G Color's firmware layout](4g-color-firmware-layout.md)
(ticket 0173).

Marks: **V** we checked it against the Color's image, as the columns say. **R** reported by Rockbox or another
project and not checked by us. **P** needs a player, or a run in an emulator that models the Color.

Every address is an `osos` image offset, as in `sdk/apple.ld`, unless it is a RAM address (`0x10...`, `0x14...`) or
a fast-RAM address (`0x40...`). "3.1.1" is the 4G mono's `osos` in `Firmware-4.3.1.1`; "1.2.1" is the Color's in
`Firmware-11.4.2.1` (the Photo's `Firmware-5.4.2.1` is the same bytes), both in `~/ipod-research/*/stock/`.

## Answer

Every code address the core uses was found in 1.2.1 or shown to have no counterpart. Of 225 code entries (219
distinct addresses: the 125 entries of `sdk/apple.ld`, the 14 hook sites, 28 in-place fixes, 18 addresses
`hooks.S` jumps to or names, and 40 functions the hooks, the core and the notes rely on), 222 have a place in 1.2.1
(V) and 3 have none: `site_marquee_pause` and two branch targets of the long-audiobook cached-read fix. The RAM,
fast-RAM and image data, the script IDs and most resource IDs the core names were found by the code that names
them (V). No prior art covers the 4G Color: every entry is new work.

1.2.1 is the same code base as 3.1.1, but a larger build of it. Most functions match 3.1.1's word for word once
branch targets and literal-pool offsets are masked (161 entries by instruction pattern alone, V). Addresses move by
between `-0x12498` (`udiv64`, `0x13f08` to `0x1a70`) and `+0x1cc65c` (the AAC code near the image's end), not by
one shift. What differs, beyond addresses:

- **The core's memory does not fit where it sits on the 4G mono.** The core's loaded image is 41,604 bytes and fits
  the Color's 51,936 bytes between `osos`'s end and Apple's statics, with 10,332 to spare. Its `.bss` and `.noinit`
  (74,524 bytes) do not: the core needs 116,128 bytes there and has 51,936. The largest part is the heap report's
  36 KiB buffer.
- **Apple's file layer and allocator were rewritten.** The eight file functions and `apple_seek` are new code,
  found through their call sites, which call them with the same arguments (V). `apple_current_volume` returns 0 on
  1.2.1: volumes are indices. `apple_alloc` keeps `(bytes, 2)` but goes to a pool object at `[0x1054f1ec]`, so the
  heap report's control block, region table and free list (`0x103ca088` to `0x103cdcb8`) have no counterpart.
- **Script and resource IDs are renumbered.** The script program has 712 functions and 80 globals against 617 and
  75; `G[0x99d]` is `G[0xba0]`, `0x74a` is `0x8ec` (V). Many `Str ` and value IDs moved: Settings' Shuffle row
  `0x27b5` is `0x27bd`, Now Playing's lines `0x3320` to `0x3322` are `0x3324` to `0x3326`, the show notes'
  `0x5001` is `0x5581` (V). `rainbos.h` publishes some of these to extensions.
- **Some objects grew.** The playback engine's fields moved by 4, the music manager's by `0x10` past about `+0xab0`,
  the scrolling text view's by `0xd0`, a text view's flag from `+0xd4` to `+0x1a0`, a string object's text pointer
  from `+0` to `+4` (V). The core itself uses one: the read-ahead cache object at `+0xb74`, not `+0xb64`.
- **Three hooks need a different stub or design.** The disk-mode unmount `0xd8ad8` loads `mov r0, #0` where 3.1.1
  called `apple_current_volume`, so `hook_unmount` displaces `0xe3a00000` at `0xd8adc`. Long Names' two sites
  changed: 1.2.1's marquee step has no overrun test and its pause has no `* 3 / 10`. The cached-read fix's code was
  rewritten (see the checks).
- **Fast RAM moved.** Apple's EQ code runs `0x120` bytes lower (`0x40000314`, `0x400008b0`), the EQ block and work
  buffer `0x44` higher (V, scatter table).
- **The crash screen needs a colour LCD driver.** Apple's 1.2.1 drives its screen through `0x70008a00`, not the
  mono's `0x70003000` (V that the code names them; R for how, from Rockbox).

All the bugs the core fixes are in 1.2.1 (V): shuffle Bugs 2 and 3, the WAV early stop and the four audiobook
limits. Apple's hidden `+0x93` shuffle mode, script 2120's hold binding and the podcast show notes screen are there
too, with new IDs.

## Method

1. **Masked instruction matching.** Both `osos` images were read as ARM words. Each word was masked: a `b` or `bl`
   to its opcode, a `pc`-relative `ldr`, `str` or `add` to its registers, and a word that looks like an address
   (`< 0x600000`, `0x10...`, `0x40...`) to one token. Every 8-word run of masked words that occurs once in each
   image became an anchor: 482,586 of them. For each 3.1.1 address, the anchors within 256 words give candidate
   shifts, and the shift whose 24-word masked window agrees best wins (score "pattern n/24" or "n/25" in the
   table; a site's window runs 12 words each side).
2. **Callers.** For each function, its callers' `bl` sites were matched as in 1, and the `bl` there in 1.2.1 gives
   the function's address ("callers a/b": a of b matched call sites agree). This finds functions whose bodies
   changed, such as the file layer.
3. **Inside a matched function.** A site that did not match on its own was searched within its function's match
   ("in function").
4. **Reading.** Where 1 to 3 gave nothing, or gave a weak score, both images were disassembled side by side with
   capstone and read ("read"); each such row says what was compared.
5. **Data.** A RAM or fast-RAM address was found by the code that loads it: the `ldr` that loads it (or a base
   below it plus the following access's offset) was matched in 1.2.1 and its literal read ("literal a/b").
6. **Script IDs.** `TCmd` `0x2380` was parsed in both images (`0x1b56d0` and `0x26f914`). Functions with the same
   argument count, local count and code length were paired where one 1.2.1 function fitted best, and the 16-bit
   operands of the global-push opcodes `0x3b`, `0x6c`, `0x6d` and `0x7f` at equal positions voted for each ID's
   new number.
7. **Size.** The core was built from `rainbos-4g` as it is (`core/build.py --stock Firmware-4.3.1.1 --version 0.1`)
   into the scratch folder, and its sections measured with `arm-none-eabi-size`.

Ghidra was not used; capstone 5.0.7 in a venv did the disassembly. The scripts were scratch and are deleted, as
the agent rules ask; the method above is enough to repeat them.

## The table

Columns: the core's name for the entry; its kind (`func` a function's first instruction, `site` one instruction,
`patch` a run of words a fix rewrites, `vector` an exception vector); its 3.1.1 address; its 1.2.1 address; how it
was found; what was checked; the mark; and what changed. "Exact word" means the 1.2.1 word at the address equals
3.1.1's, which is what a hook's displaced instruction or a fix's expected bytes need.

### The core's hook sites (`build.py` `HOOKS`)

Each must hold the instruction its stub displaces. 13 of 14 do; `hook_unmount` does not (see the note).

| Entry | Kind | 3.1.1 | 1.2.1 | Found by | Check | Mark | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hook_boot | site | `0xd31b8` | `0xf7ea0` | pattern 24/25 | exact word | V |  |
| hook_import | site | `0xb7420` | `0xd277c` | pattern 25/25 | exact word | V |  |
| hook_event | site | `0x7cdec` | `0x86e20` | pattern 25/25 | exact word | V |  |
| hook_lookup | site | `0x94b7c` | `0xa9db8` | pattern 25/25 | exact word | V |  |
| hook_resource | site | `0x755d8` | `0x7dcac` | pattern 25/25 | exact word | V |  |
| hook_eq_precut | site | `0x1059bc` | `0x13d054` | pattern 25/25 | exact word | V |  |
| hook_artists_recount | site | `0xe049c` | `0x10ac14` | pattern 25/25 | exact word | V |  |
| hook_about_version | site | `0x766c4` | `0x7f720` | pattern 21/25 | exact word | V |  |
| hook_dsp_out | site | `0x115c1c` | `0x150c38` | pattern 20/25 | exact word | V |  |
| hook_unmount | site | `0xbb804` | `0xd8adc` | read | different instruction | V | 1.2.1's unmount `0xd8ad8` never calls current_volume; it pushes and loads `mov r0, #0`, so the stub must displace `0xe3a00000` |
| hook_hold | site | `0xb1cd4` | `0xcc57c` | pattern 24/25 | exact word | V |  |
| crash_undef | vector | `0x4` | `0x4` | same offset | exact word | V |  |
| crash_prefetch | vector | `0xc` | `0xc` | same offset | exact word | V |  |
| crash_data | vector | `0x10` | `0x10` | same offset | exact word | V |  |

### The in-place fixes (`SHUFFLE_FIXES`, `WAV_FIXES`, `AUDIOBOOK_FIXES`, `NOW_PLAYING_FIXES`, fast EQ)

A patch row's "exact" count is over the words the fix replaces.

| Entry | Kind | 3.1.1 | 1.2.1 | Found by | Check | Mark | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| shuffle Bug 3 inner loop | patch | `0x4b884` | `0x451c4` | pattern 38/38 | 13/14 words exact; the other is the `bl` to the random index | V |  |
| shuffle Bug 2 seed | patch | `0xa6e34` | `0xc0798` | pattern 23/31 | 6/7 words exact; the other is the seed's `bl` | V | the whole of `0xc078c` and its generator `0xcf698` match 3.1.1's |
| random index | func | `0xa6e28` | `0xc078c` | pattern 24/24, callers 3/3 | exact word | V |  |
| timer seed read | func | `0x93f1c` | `0xa9158` | pattern 24/24 | a `b` veneer | V |  |
| Bug 2 branch target | site | `0xa6e50` | `0xc07b4` | pattern 24/25 | exact word | V |  |
| Bug 3 loop target | site | `0x4b888` | `0x451c8` | pattern 25/25 | exact word | V |  |
| WAV decoder | func | `0x4f05c` | `0x49f64` | pattern 24/24 | exact word | V |  |
| WAV early stop | patch | `0x4f09c` | `0x49fa4` | pattern 25/25 | exact word | V |  |
| mdhd version branch | patch | `0x135774` | `0x17c380` | pattern 25/25 | exact word | V |  |
| AAC seek ms (1) | patch | `0x351bdc` | `0x51e238` | pattern 25/25 | exact word | V |  |
| AAC seek ms (1) divisor | patch | `0x351be8` | `0x51e244` | pattern 26/26 | 2/2 words exact | V |  |
| AAC skip ms (2) | patch | `0x3514bc` | `0x51db18` | pattern 25/25 | exact word | V |  |
| AAC skip ms (2) divisor | patch | `0x3514c4` | `0x51db20` | pattern 26/26 | 2/2 words exact | V |  |
| chapter ms | patch | `0x1156ec` | `0x150708` | pattern 26/26 | 2/2 words exact | V |  |
| chapter store 0 | patch | `0x115678` | `0x150694` | pattern 25/25 | exact word | V |  |
| chapter cap 127 (1) | patch | `0x1156cc` | `0x1506e8` | pattern 25/25 | exact word | V |  |
| chapter cap 127 (2) | patch | `0x1156d8` | `0x1506f4` | pattern 25/25 | exact word | V |  |
| chapter store n | patch | `0x115714` | `0x150730` | pattern 26/26 | 2/2 words exact | V |  |
| chapter copy | patch | `0x105ac8` | `0x13d160` | pattern 25/25 | exact word | V |  |
| chapter cap 127 (3) | patch | `0x131f38` | `0x17696c` | pattern 23/25 | exact word | V |  |
| track chapter table literal | patch | `0x131f5c` | `0x176990` | pattern 24/25 | a literal: `0x146b1b00`, was `0x14514ee0` | V |  |
| player chapter cap 128 | patch | `0xdc808` | `0x104444` | pattern 26/26 | 2/2 words exact | V |  |
| player chapter table literal | patch | `0xdc840` | `0x10447c` | pattern 25/25 | a literal: `0x1054eac0`, was `0x103c99c8` | V |  |
| cached read end | patch | `0x57b98` | none | read | no counterpart | V | the fix's branch point has no 1:1 site; the decision is at `0xd2d98` to `0xd2df0` |
| entry to position | patch | `0x7205c` | `0x795cc` | pattern 25/25 | exact word | V |  |
| ID to entry | patch | `0x65394` | `0x673f0` | pattern 25/25 | exact word | V |  |
| build order cache | patch | `0x3a768` | `0x2de14` | pattern 25/25 | exact word | V |  |
| EQ stage and scaling passes | patch | `0x33c348` | `0x5087bc` | pattern 128/130 | 104/106 words exact; the 2 others are fast-RAM literals, `0x120` lower | V | runs at `0x40000314` |
| EQ entry | patch | `0x33c8e0` | `0x508d58` | pattern 68/80 | 51/56 words exact; 3 `bl` one word nearer, 2 literals (EQ block, work buffer) | V | runs at `0x400008b0` |

### Addresses `hooks.S` jumps to or names

| Entry | Kind | 3.1.1 | 1.2.1 | Found by | Check | Mark | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mdhd case | site | `0x13576c` | `0x17c378` | pattern 25/25 | exact word | V |  |
| mdhd refusal | site | `0x1357e0` | `0x17c3ec` | pattern 25/25 | exact word | V |  |
| short read failure | site | `0x1357e4` | `0x17c3f0` | pattern 25/25 | exact word | V |  |
| parser loop after mdhd | site | `0x135848` | `0x17c454` | pattern 25/25 | exact word | V |  |
| parser read | func | `0x141be0` | `0x18994c` | pattern 24/24, callers 60/60 | exact word | V |  |
| udiv64 | func | `0x13f08` | `0x1a70` | pattern 24/24, callers 17/17 | exact word | V |  |
| chapter reader | func | `0x11561c` | `0x150638` | pattern 24/24, callers 1/1 | exact word | V |  |
| chapter reader add | site | `0x11570c` | `0x150728` | pattern 25/25 | exact word | V |  |
| track chapter copy | func | `0x131f20` | `0x176954` | pattern 23/24, callers 1/1 | exact word | V |  |
| parser chapter copy | func | `0x105aa8` | `0x13d140` | pattern 24/24, callers 1/1 | exact word | V |  |
| player chapter getter | func | `0xdc76c` | `0x1043a8` | pattern 24/24, callers 3/3 | exact word | V |  |
| cached file read | func | `0x57adc` | `0xd2c60` | read (same `0x74726368` tag test) | body read | V | rewritten around a position getter `0x79b58`; it checks that the segment is filled before copying |
| cached read: disk | site | `0x57bc0` | `0xd2df4` | read | equivalent path | V | disk read through `[r6 + 0x144]` |
| cached read: -7 | site | `0x57c94` | none | read | no counterpart | V |  |
| cached read: copy | site | `0x57ba8` | `0xd2eec` | read | equivalent path | V | walks segments from r7, which can be 0 here: reading, not run |
| build order cache, 2nd instruction | site | `0x3a76c` | `0x2de18` | pattern 25/25 | exact word | V |  |

### The SDK symbol file (`sdk/apple.ld`)

`apple_*` rows are functions, `site_*` rows instructions; `site_parse_start`, `site_import_tracks` and `site_append` are functions' first instructions.

| Entry | Kind | 3.1.1 | 1.2.1 | Found by | Check | Mark | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| apple_current_volume | func | `0xa2b60` | `0xbc488` | callers 20/20 | call sequence read | V | 1.2.1 returns 0, a volume index: `mov r0, #0; mov pc, lr` |
| apple_open | func | `0xa33d4` | `0xbc9d8` | callers 10/10 | call sequence read | V | rewritten file layer; same (vol, path, mode) at the call sites |
| apple_read | func | `0xa34a8` | `0xbcb14` | callers 5/5 | call sequence read | V | rewritten file layer |
| apple_write | func | `0xa38e4` | `0xbcc78` | callers 6/6 |  | V | rewritten file layer |
| apple_close | func | `0xa2188` | `0xbc008` | callers 10/10 |  | V | rewritten file layer |
| apple_opendir | func | `0xa3790` | `0xbcbe8` | callers 1/1 | call site read: (vol, path, 0, 1 on the stack) | V | rewritten file layer |
| apple_readdir | func | `0xa2970` | `0xbc374` | callers 1/1 | call site read | V | rewritten file layer |
| apple_closedir | func | `0xa2a90` | `0xbc41c` | callers 2/2 | call site read | V | rewritten file layer |
| apple_resource | func | `0x72a88` | `0x7a34c` | pattern 24/24, callers 17/17 | exact word | V |  |
| apple_alloc | func | `0xd97b8` | `0x101354` | callers 27/27 | body read | V | a different allocator: tail-calls `0xb21d4(pool, bytes, flags)` with the pool at `[0x1054f1ec]`; still `(bytes, 2)` |
| apple_free | func | `0xd9a50` | `0x1015f8` | callers 47/47 | body read | V | same shape as 3.1.1 |
| apple_new_function | func | `0x12e894` | `0x1724e0` | pattern 24/24, callers 3/3 | exact word | V |  |
| apple_store_ref | func | `0xe7658` | `0x116428` | pattern 17/24, callers 51/51 | exact word | V |  |
| apple_find_global | func | `0x94bd0` | `0xa9e0c` | pattern 24/24, callers 2/2 | exact word | V |  |
| apple_call | func | `0x12e068` | `0x171cb4` | pattern 24/24, callers 2/2 | exact word | V |  |
| apple_title_save | func | `0x1ba10` | `0xa690` | pattern 24/24 | exact word | V |  |
| apple_title | func | `0x1b848` | `0xa4c8` | pattern 24/24 | exact word | V |  |
| apple_clear_key | func | `0x1b9e0` | `0xa660` | pattern 24/24 | exact word | V |  |
| apple_on_key | func | `0x1b964` | `0xa5e4` | pattern 24/24 | exact word | V |  |
| apple_on_enter | func | `0x1b924` | `0xa5a4` | pattern 24/24 | exact word | V |  |
| apple_on_return | func | `0x1ba9c` | `0xa71c` | pattern 24/24 | exact word | V |  |
| apple_list_header | func | `0x1bad8` | `0xa758` | pattern 24/24 | exact word | V |  |
| apple_artists_count | func | `0xe0498` | `0x10ac10` | pattern 24/24, callers 3/3 | exact word | V |  |
| apple_browse_mode | func | `0xe2dac` | `0x10debc` | pattern 24/24, callers 3/3 | exact word | V |  |
| apple_read_string_element | func | `0xb8880` | `0xd4c30` | callers 8/8 | body read | V | frame 4 bytes larger |
| apple_pool_text | func | `0x76c90` | `0x7fe4c` | pattern 24/24, callers 27/27 | exact word | V |  |
| apple_hold_pools | func | `0x98b48` | `0xaf294` | pattern 24/24, callers 9/9 | exact word | V |  |
| apple_release_pools | func | `0xdfa74` | `0x109f54` | pattern 24/24, callers 7/7 | exact word | V |  |
| apple_browse_list | func | `0x6bdac` | `0x6ff00` | pattern 22/24 | different offset | V | `ldrb r1, [r0, #0xab6]`, was `#0xab5` |
| apple_browse_node | func | `0x6e4ac` | `0x74ad4` | pattern 24/24, callers 2/2 | exact word | V |  |
| apple_browse_keep | func | `0x4e028` | `0x489dc` | pattern 24/24, callers 6/6 | exact word | V |  |
| apple_record_artist | func | `0x78604` | `0x81c34` | pattern 24/24, callers 5/5 | exact word | V |  |
| site_about_version_counted | site | `0x766d4` | `0x7f730` | pattern 23/25 | exact word | V |  |
| site_parse_start | func | `0xd31b4` | `0xf7e9c` | callers 2/2 | exact word | V |  |
| site_import_skip | site | `0xb6ec4` | `0xd20f4` | pattern 25/25 | exact word | V |  |
| site_artist_row_name | site | `0x6e60c` | `0x74c34` | pattern 25/25 | exact word | V |  |
| site_artist_count | site | `0x71598` | `0x78ad0` | pattern 25/25 | exact word | V |  |
| site_artist_choose | site | `0xc55b0` | `0xe5a08` | pattern 25/25 | exact word | V |  |
| site_keep_artist | site | `0x4e0c8` | `0x48a7c` | pattern 25/25 | exact word | V |  |
| site_shuffle_albums | site | `0xd0b30` | `0xf4060` | pattern 25/25 | exact word | V |  |
| site_eq_presets_made | site | `0x98134` | `0xadc00` | in function | exact word | V | the library's flag moved from `+0xbc2` to `+0xbd2`; its preset list likely `+0xbcc`, unchecked |
| apple_eq_preset_add | func | `0xbaa5c` | `0xd7970` | pattern 23/24, callers 2/2 | exact word | V |  |
| apple_eq_preset_find | func | `0x64504` | `0x66188` | pattern 22/24, callers 4/4 | exact word | V |  |
| apple_eq_preset_choose | func | `0xc5cf0` | `0xe61e8` | pattern 23/24, callers 3/3 | exact word | V |  |
| apple_list_row | func | `0x1b758` | `0xa3d8` | pattern 24/24 | exact word | V |  |
| apple_view_find | func | `0x5d4e4` | `0x5ce10` | pattern 24/24, callers 56/56 | exact word | V |  |
| apple_list_select | func | `0xc60ac` | `0xe6610` | pattern 23/24 | exact word | V |  |
| site_list_wheel | site | `0x86700` | `0x91f44` | pattern 24/25 | exact word | V |  |
| apple_list_event | func | `0x8150c` | `0x8c288` | pattern 24/24, callers 2/2 | exact word | V |  |
| apple_list_draw | func | `0x5cdc4` | `0x5c3f0` | pattern 24/24 | exact word | V |  |
| apple_list_to_top | func | `0xab52c` | `0xc526c` | pattern 20/24 | exact word | V |  |
| apple_view_invalidate | func | `0x9107c` | `0xa50fc` | pattern 24/24, callers 16/16 | exact word | V |  |
| apple_view_shown | func | `0xe3ddc` | `0x11083c` | callers 21/21 | first 6 words equal | V |  |
| apple_wheel_click | func | `0x625f4` | `0x64164` | pattern 24/24, callers 8/8 | a `b`, offset differs | V |  |
| apple_ms | func | `0x6c218` | `0x703a0` | callers 9/9 | first 7 words equal | V |  |
| apple_timer_init | func | `0x8bddc` | `0x9e7c8` | pattern 24/24, callers 14/14 | exact word | V |  |
| apple_timer_period | func | `0xcdd84` | `0xf1098` | pattern 24/24, callers 27/27 | exact word | V |  |
| apple_timer_start | func | `0xd2bd0` | `0xf7708` | pattern 24/24, callers 30/30 | exact word | V |  |
| apple_timer_stop | func | `0xd3aa0` | `0xf8d00` | pattern 24/24, callers 27/27 | exact word | V |  |
| apple_gc_clip | func | `0xc9c2c` | `0xeb2a4` | pattern 23/24, callers 6/6 | exact word | V |  |
| apple_gc_new | func | `0xf745c` | `0x12aa8c` | pattern 24/24, callers 8/8 | exact word | V |  |
| apple_gc_view | func | `0x66efc` | `0x69a38` | pattern 24/24, callers 4/4 | exact word | V |  |
| apple_gc_colour | func | `0xcac3c` | `0xecba8` | callers 9/9 | first 2 words equal | V |  |
| apple_gc_fill | func | `0xa4a38` | `0xbddf4` | read | body read: same rect arithmetic | V | passes the gc's colour bytes at `+0x10` and `+0x11` straight on; 3.1.1 converts through `0x6ca94` first |
| apple_gc_done | func | `0x102318` | `0x138608` | pattern 24/24, callers 15/15 | exact word | V |  |
| apple_seek | func | `0xa3588` | `0xbcb88` | callers 5/5 | body differs | V | rewritten file layer |
| apple_copybits | func | `0xd6f6c` | `0xfe8bc` | callers 2/2 | body read | V | same arguments; frame 8 bytes larger |
| site_np_string | site | `0x7492c` | `0x7cf2c` | read | function start after the same `'Str '` literal | V | push is `{r4-sl, lr}`; IDs it answers moved, see resource IDs |
| site_view_draw | site | `0x5cd58` | `0x5c384` | in function | exact word | V |  |
| site_text_drawn | site | `0x5bac0` | `0x5aa7c` | in function | exact word | V | the text view's byte at `+0xd4` is at `+0x1a0`; its gc at `+0x6c`, not `+0x68` |
| site_event | site | `0x7cdf0` | `0x86e24` | pattern 25/25 | exact word | V |  |
| apple_ring_empty | func | `0x12c970` | `0x1703b4` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_engine_wait | func | `0x129614` | `0x16c600` | pattern 20/24 | exact word | V |  |
| apple_ring_count | func | `0x12354c` | `0x164184` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_request_position | func | `0xdc944` | `0x104580` | pattern 24/24, callers 5/5 | exact word | V |  |
| site_gl_request | site | `0x89d80` | `0x9bab4` | pattern 25/25 | exact word | V |  |
| site_gl_tick | site | `0x81050` | `0x8bd20` | pattern 21/25 | exact word | V |  |
| site_gl_prefs_save | site | `0xa79e8` | `0xc14c4` | in function | exact word | V | flag at `+0xb60`, was `+0xb50` |
| site_gl_eof_drain | site | `0x116eac` | `0x151f24` | in function | exact word | V | queue offset `0x2e80` now a literal |
| site_gl_tx_mode | site | `0x123f9c` | `0x164cc4` | pattern 25/25 | exact word | V |  |
| site_gl_command | site | `0x116774` | `0x1517c4` | in function | same instruction, other offset | V | `ldrb r0, [r4, #0x318]`; the engine's fields moved by 4 |
| site_gl_play_stop | site | `0x116e30` | `0x151ea4` | in function | exact word | V | running flag at `+0x944` |
| site_gl_output_mode | site | `0x116000` | `0x151034` | in function | same instruction, other offset | V | `ldr r0, [r4, #0xe84]` |
| site_gl_ring_setup | site | `0x14ceec` | `0x19754c` | pattern 25/25 | exact word | V |  |
| site_gl_track_start | site | `0x116480` | `0x1514b4` | in function | exact word | V |  |
| site_gl_track_started | site | `0x11648c` | `0x1514c0` | in function | different instruction | V | `str sl, [r8, #0x944]`, was `str r0, [r8, #0x940]` |
| site_gl_other_decoder | site | `0x115f60` | `0x150fa0` | in function | same instruction, other offset | V | `ldr r0, [r4, #0xe84]` |
| site_gl_wav_short | site | `0x4f0d0` | `0x49fd8` | pattern 25/25 | exact word | V |  |
| site_gl_worker_dsp | site | `0x15a8c4` | `0x1a7040` | in function | exact word | V |  |
| site_gl_worker_bytes | site | `0x15a8cc` | `0x1a7048` | in function | exact word | V |  |
| site_gl_mp3_open | site | `0xdb594` | `0x1031c4` | pattern 25/25 | exact word | V |  |
| site_gl_aac_open | site | `0xdbe78` | `0x103aa8` | pattern 25/25 | exact word | V |  |
| site_gl_import | site | `0xb693c` | `0xd1b6c` | pattern 25/25 | exact word | V |  |
| site_import_tracks | func | `0xb6748` | `0xd1978` | pattern 24/24, callers 1/1 | exact word | V |  |
| site_import_kind | site | `0xb6c14` | `0xd1e44` | pattern 25/25 | exact word | V |  |
| apple_browse_nth | func | `0x6e400` | `0x74a28` | pattern 24/24, callers 30/30 | exact word | V |  |
| apple_file_tell | func | `0x39d90` | `0x2d384` | pattern 24/24, callers 6/6 | exact word | V |  |
| apple_text_width | func | `0xd82a4` | `0xffd48` | pattern 24/24, callers 4/4 | exact word | V |  |
| site_append | func | `0x47ea4` | `0x409fc` | pattern 24/24, callers 4/4 | exact word | V |  |
| apple_hold_add | func | `0xb1cd4` | `0xcc57c` | pattern 24/24 | exact word | V |  |
| apple_append | func | `0x47ea4` | `0x409fc` | pattern 24/24, callers 4/4 | exact word | V |  |
| apple_add_row | func | `0x472f0` | `0x3fcf8` | pattern 24/24, callers 4/4 | exact word | V |  |
| apple_add_all | func | `0x48878` | `0x416bc` | pattern 24/24, callers 6/6 | exact word | V |  |
| apple_count_all | func | `0x4de7c` | `0x48830` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_play_order | func | `0x79418` | `0x82a48` | pattern 24/24, callers 8/8 | exact word | V |  |
| apple_remove | func | `0x515e0` | `0x4d4e8` | pattern 24/24, callers 7/7 | exact word | V |  |
| apple_list_build_order | func | `0x3a768` | `0x2de14` | pattern 24/24, callers 7/7 | exact word | V |  |
| apple_list_resolve_order | func | `0x9afbc` | `0xb2f28` | pattern 24/24, callers 6/6 | exact word | V |  |
| apple_list_valid | func | `0xaa4f4` | `0xc3fcc` | pattern 24/24, callers 22/22 | exact word | V |  |
| apple_list_free_cache | func | `0x53a4c` | `0x4fee4` | pattern 24/24, callers 15/15 | exact word | V |  |
| site_marquee_stepped | site | `0xc4370` | `0xe44dc` | read | no counterpart | V | 1.2.1's step `0xe44b0` has no frame read or overrun test; it ends in `b 0xa50fc` (invalidate) at `0xe44dc`, r0 the view, and its fields are `+0xd0` on 3.1.1's (`+0x1bc` offset, `+0x1f4` pause byte) |
| site_marquee_pause | site | `0xd2ad4` | none | read | absent | V | 1.2.1's `0xf7388` passes the start pause `[r4, #0x1b4]` to the timer as it is, at `0xf73d8`, with no `* 3 / 10` |
| apple_chapter_count | func | `0x3d67c` | `0x3177c` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_chapter_start | func | `0x3d638` | `0x31738` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_chapter_name | func | `0x3d198` | `0x31298` | pattern 24/24 | exact word | V |  |
| apple_play_row | func | `0xa781c` | `0xc12f8` | pattern 24/24, callers 1/1 | exact word | V |  |
| apple_play_seek | func | `0xa9c14` | `0xc36ec` | pattern 24/24, callers 3/3 | exact word | V |  |
| site_np_counter | site | `0x74f0c` | `0x7d550` | pattern 15/25 | exact word and the next 4 | V |  |
| site_np_elapsed | site | `0x74e74` | `0x7d4bc` | read | exact word; calls the elapsed formatter `0x7f964` (from `0x768bc`) | V | the frame is 4 bytes smaller: `sp + 0x1f8` for 3.1.1's `0x1fc` |
| apple_audio_chapters | func | `0xa80ac` | `0xc1b8c` | callers 2/2 | body read | V | same tests (`-0x31`, `-3`, `+0x2ac`); calls `0xc1d4c` where 3.1.1 branches to `0xdc728` |
| apple_audio_chapter | func | `0xa81a8` | `0xc1c8c` | pattern 24/24, callers 1/1 | exact word | V |  |
| site_notes_title | site | `0x72400` | `0x799c0` | pattern 25/25 | exact word | V |  |
| site_notes_length | site | `0x722b0` | `0x7986c` | in function | exact word | V |  |
| site_notes_text | site | `0x72358` | `0x79918` | pattern 25/25 | exact word | V |  |
| site_music_tick | site | `0xd1c58` | `0xf5b7c` | in function | same instruction, other register and offset | V | `ldrb r0, [r4, #0x924]`; the browse object is in r5, not r4 |

### Functions the hooks, the core and the notes rely on

Named in `hooks.S`, `core.c`, `list.c`, `eq.c`, `audio.c` and `apple.ld`'s comments; the core calls some and relies on what the others do.

| Entry | Kind | 3.1.1 | 1.2.1 | Found by | Check | Mark | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| parse driver (hook_boot's function) | func | `0xd31b4` | `0xf7e9c` | callers 2/2 | exact word | V |  |
| event loop | func | `0x7cdc4` | `0x86df8` | pattern 24/24, callers 1/1 | exact word | V |  |
| EQ loader | func | `0x105884` | `0x13cf1c` | pattern 24/24, callers 3/3 | exact word | V |  |
| DSP chain | func | `0x115b68` | `0x150b84` | pattern 21/24, callers 1/1 | exact word | V |  |
| DSP chain's EQ call | site | `0x115c18` | `0x150c34` | pattern 20/25 | a `bl`, offset differs | V |  |
| Artists count (hook_artists_recount) | func | `0xe0498` | `0x10ac10` | pattern 24/24, callers 3/3 | exact word | V |  |
| disk-mode unmount | func | `0xbb7fc` | `0xd8ad8` | callers 1/1 (from `0xf9014` in the USB handler) | body read | V | same retry on -0x1d with `0x16b730(0, 0/1)` |
| hold-Select add, after push | site | `0xb1cd8` | `0xcc580` | pattern 24/25 | exact word | V |  |
| resource lookup | func | `0x75584` | `0x7dc58` | pattern 24/24, callers 52/52 | exact word | V |  |
| About screen | func | `0x7669c` | `0x7f6f8` | pattern 22/24, callers 1/1 | exact word | V |  |
| version formatter | func | `0x128b4c` | `0x16b8a8` | pattern 24/24, callers 2/2 | exact word | V |  |
| About's text converter | func | `0x465d0` | `0x3f59c` | pattern 24/24, callers 5/5 | exact word | V |  |
| About's counted-string converter | func | `0x47e38` | `0x4083c` | callers 4/4 | first word | V |  |
| global lookup | func | `0x949d0` | `0xa9c0c` | pattern 24/24, callers 2/2 | exact word | V |  |
| global ID check | func | `0x12f410` | `0x17305c` | pattern 24/24, callers 3/3 | exact word | V |  |
| native function constructor use in lookup | site | `0x94978` | `0xa9bb4` | pattern 25/25 | exact word | V |  |
| Apple's cache flush | func | `0x6696c` | `0x68e8c` | pattern 24/24, callers 1/1 | exact word | V |  |
| wheel interrupt | func | `0x149638` | `0x193384` | pattern 24/24, callers 1/1 | exact word | V |  |
| wheel command send | func | `0x1556c4` | `0x1a1644` | pattern 24/24, callers 3/3 | exact word | V |  |
| read-ahead cache set-up | func | `0x49d40` | `0x43014` | read (same 'NUHC' literal), caller `0xd8180` | body read | V | the cache object is at `+0xb74` of the driver's object, not `+0xb64`; 1.2.1 fills the count at `+0xc` through `0x18b1ec`, not a loop |
| disk power switch | func | `0x10ef6c` | `0x1474a8` | callers 8/8 | body differs | V | rewritten; the core only names it in a comment |
| settings' shuffle start | func | `0xd0abc` | `0xf3fec` | pattern 24/24, callers 6/6 | exact word | V |  |
| album shuffle | func | `0x4b5cc` | `0x44f0c` | pattern 24/24, callers 2/2 | exact word | V |  |
| EQ veneer | func | `0x208f0` | `0xf558` | callers 2/2 | exact words | V | its literal `0xf55c` holds `0x400008b0` |
| library preset step | func | `0x980bc` | `0xadb88` | pattern 22/24, callers 1/1 | exact word | V |  |
| list wheel handler | func | `0x86670` | `0x91eb4` | pattern 19/24 | exact word | V |  |
| music tick (browse) | func | `0xd1c3c` | `0xf5b60` | callers 3/3 |  | V |  |
| end-of-file drain | func | `0x116e94` | `0x151f0c` | callers 1/1 |  | V |  |
| play command stop | func | `0x116e0c` | `0x151e7c` | callers 4/4 | body read | V |  |
| ring set-up caller | func | `0x14ce68` | `0x1974c8` | pattern 24/24, callers 2/2 | exact word | V |  |
| ring set-up | func | `0x14dcd4` | `0x198564` | pattern 24/24, callers 1/1 | exact word | V |  |
| output set-up call target | func | `0x113090` | `0x14c8dc` | pattern 23/24, callers 3/3 | exact word | V |  |
| prefs save | func | `0xa79d8` | `0xc14b4` | callers 2/2 |  | V |  |
| marquee step | func | `0xc42e8` | `0xe44b0` | read | body read | V | see site_marquee_stepped |
| marquee pause | func | `0xd2a78` | `0xf7388` | callers 3/3 | body read | V | fields `+0xd0`: step interval `+0x1b0`, start pause `+0x1b4`, width `+0x1c0`, pause byte `+0x1f4` |
| frame getter | func | `0x9868c` | `0xaec48` | callers 6/6 | body read | V |  |
| Now Playing string provider | func | `0x7492c` | `0x7cf2c` | read | as site_np_string | V |  |
| show notes provider | func | `0x750fc` | `0x7d7c4` | pattern 22/24 | exact word | V |  |
| show notes text | func | `0xc3504` | `0xe3018` | pattern 23/24 | different first word | V | the string object holds its UTF-8 pointer at `+4`, not `+0` |
| USB set-configuration handler | func | `0xd3c34` | `0xf8eb8` | pattern 24/24 | exact word | V |  |
| browse rows method | func | `0x48ffc` | `0x75cd8` | vtable word + vtable | 39 of 64 vtable words map to mapped functions | V | 3.1.1's method is `0x26294 + 0x48ffc = 0x6f290`; 1.2.1's word at `0x15bd4` holds `0x6016c` |

### RAM, fast RAM and image data

| Entry | 3.1.1 | 1.2.1 | Found by | Mark | Note |
| --- | --- | --- | --- | --- | --- |
| Random index state (`SHUFFLE_FIXES`, Bug 2) | `0x10419d8c`, state `+4`, flag `+8` | `0x105b21e8` | the literal of the random index `0xc078c`, whose code is 3.1.1's | V | |
| MP4 parser's static object (chapter table at `+0x20`) | `0x1451e030` | `0x146bade4` | literal 6/6 | V | |
| Track chapter table | `0x14514ee0` | `0x146b1b00` | literal 1/1 (`0x176990`) | V | |
| Player chapter table | `0x103c99c8` | `0x1054eac0` | literal 1/1 (`0x10447c`) | V | |
| Held buttons (`BUTTONS`) | `0x10419c6c` | `0x105b20c4` | the wheel interrupt `0x193384` is 3.1.1's `0x149638` word for word; its base literal `0x10419c50` is `0x105b20a8`, field `+0x1c` | V | |
| ATA device object (`ATA_DEVICE`) | `0x1041fb90` | `0x105f0508` | the singleton getter `0x847e0` is 3.1.1's `0x7afe8` | V | model at `+0x13` and firmware at `+0x3b` not checked on 1.2.1 (P) |
| Script global scope (`GLOBAL_SCOPE`) | `0x1041bab4` | `0x105b5da0` | base and offset at 12/12 sites | V | |
| Heap control block (`HEAP_FREE` .. `HEAP_REGIONS`) | `0x103ca088` .. `0x103ca094` | none | 1.2.1's allocator is a pool object; where 3.1.1's allocator loads `0x103ca084`, 1.2.1's loads `0x1054f1ec`, the pool pointer | V | the heap report needs new work |
| Heap region table, free-list head | `0x103cdca0`, `0x103cdcb8` | none | as above | V | |
| List rows' font pair for `apple_text_width` | `0x10393c80`, holding `{0x27147c, 0x271614}` (Chicago) | `0x10535b6c`, holding `{0x37e960, 0x37eaf8}` (Chicago) | literal 17/17 | V | 1.2.1 also carries Espy Sans and Podium Sans pairs at `0x501588` to `0x5015f0` |
| Statics | `0x10390000 .. 0x1052f014` | `0x10530000 .. 0x106cc5cc` | 0173 | V | |
| Heap | `0x10530d24`, `0x1acf2d4` bytes (heap-at-run-time.md) | not measured; about 1.6 MiB smaller if it starts after the statics as on 3.1.1 | arithmetic | P | |

| Fast RAM | 3.1.1 | 1.2.1 | Found by | Mark | Note |
| --- | --- | --- | --- | --- | --- |
| Apple's fast-RAM code block | image `0x33bf14`, `0xf1c` bytes, to `0x40000000`; `0x604` zeroed after | image `0x5084a8`, `0xf60` bytes; `0x600` zeroed after | scatter table (`osos + 0x203b8` and `+ 0xf018`) | V | |
| EQ stage and scaling passes (`IRAM_A`) | `0x40000434` | `0x40000314` | image offset in the block | V | |
| EQ entry (`IRAM_B`, the veneer's target) | `0x400009cc` | `0x400008b0` | the veneer's literal | V | |
| EQ clamp | `0x40000598` | `0x40000478` | pattern 25/25 in the block | V | |
| EQ block (`EQ_BLOCK`) | `0x40000f54` | `0x40000f98` | literal in the EQ entry | V | |
| EQ work buffer (`EQ_WORK`) | `0x400010d8` | `0x4000111c` | literal in the EQ entry | V | |
| AAC seek code, copied from image `0x351ba8` | `0x40006cfc` | `0x40006cfc`, from image `0x51e204` | literal 3/3 | V | |
| AAC skip code | `0x40006610` | `0x40006610` | literal 2/2 | V | |
| Word tied to the heap's start (`IRAM_601C`) | `0x4000601c` | `0x4000601c` lies in the same copied block, `0x40006008 + 0x4a14` | scatter table | P | its boot value needs a run |
| Crash record (`FAST_RECORD`) | `0x40015200`, in 948 bytes from `0x40014f9c` Apple never writes | same gap: no scatter entry covers `0x4001347c .. 0x40015350` on either build | scatter table | P | whether 1.2.1's stacks reach it needs a run |

### Words in the image

| Entry | 3.1.1 | 1.2.1 | Found by | Mark |
| --- | --- | --- | --- | --- |
| EQ veneer's literal (`FAST_EQ_VENEER`) | `0x208f4`, holding `0x400009cc` | `0xf55c`, holding `0x400008b0` | veneer matched by callers 2/2 | V |
| Browse object's vtable (`BROWSE_VTABLE`) | `0x26294` | `0x15b6c` | literal 2/2; 39 of its first 64 words point at the functions this table maps | V |
| Its row text word (`BROWSE_ROWS_WORD`) and stock value | `0x262fc`, `0x48ffc` (method `0x6f290`) | `0x15bd4`, `0x6016c` (method `0x75cd8`) | as above | V |
| List view's vtable (apple.ld, Quick Scroll) | `0x29030` | `0x191ec` | literal; 50 of 64 words agree | V |
| `TCmd` `0x2380`, the script program | `0x1b56d0` | `0x26f914` | the loader `0xa0348` looks up `0x2380` as 3.1.1's `0x8cd34` does | V |
| Script 2120's code-length half-word (Hold Menu's four words) | `0x1bb168` | `0x275cb0` (function `0x9f9`, header `0x275ca8`) | script IDs, below | V |

### Script IDs

1.2.1's program has `0xbf0` global IDs against `0x9e8`, 181 constants against 157, and 712 functions against 617.
Functions take IDs `0x50` to `0xb9f` and script globals `0xba0` to `0xbef` (V). The votes are how many paired
instructions name the pair.

| Entry | 3.1.1 | 1.2.1 | Votes | Mark |
| --- | --- | --- | --- | --- |
| `G_CONTROLLER`, the screen controller | `0x99d` | `0xba0` | 398 | V |
| `G_LIST` | `0x99e` | `0xba1` | 163 | V |
| `G_BROWSE` | `0x9ad` | `0xbb1` | 144 | V |
| `G[0x9ac]`, 2120's receiver | `0x9ac` | `0xbb0` | 25 | V |
| `F_DEFAULT_KEYS` | `0x79e` | `0x946` | 22 | V |
| `F_PUSH` | `0x74a` | `0x8ec` | 65 | V |
| `F_BACK` | `0x744` | `0x8e6` | 63 | V |
| 1855, unwind to the main menu (Hold Menu) | `0x73f` | `0x8e3` | 5 | V |
| 1868 (Hold Menu) | `0x74c` | `0x8ee` | 5 | V |
| 2120, `kHld` of Menu | `0x848` | `0x9f9` | 2, and the same code with renumbered operands | V |
| 1928, the start-up script that binds it | `0x788` | `0x930` | 2, same code | V |
| Apple's list levels' on-enter handlers (`list.c` `screens[].apple_enter`) | `0x83c`, `0x82c`, `0x842`, `0x807` | `0x9ed`, `0x9dd`, `0x9f3`, `0x9b4` | code match; each names its own ID plus 3, as on 3.1.1 | V |
| Native member IDs: browse mode `0xfb`, Artists count `0xfc`, controller `0x6a`, backlight `0xcd` | | `0x100`, `0x101`, `0x6e`, `0xd1` | 11, 1, 92, 2120's code | V |
| `FIRST_EXT_ID`, above Apple's last | `0x1000` above `0x9e7` | `0x1000` is still above `0xbef` | | V |

### Resource IDs

Found where 3.1.1 code loads the ID as a literal or a `mov` immediate and the matched 1.2.1 instruction loads
another. Many IDs moved, by `+4` or `+8` in the ranges seen, but not all, so each needs its own entry. Rows marked
"not found" have no such load in code; they need 1.2.1's resource files read.

| Entry | 3.1.1 | 1.2.1 | Votes | Mark |
| --- | --- | --- | --- | --- |
| `SETTINGS_MENU` | `0x278d` | not found | | P |
| `RAINBOS_STR_ON`, `RAINBOS_STR_OFF` | `0x27a1`, `0x27a2` | not found, `0x27a2` | 0, 2 | V for `0x27a2` |
| `RAINBOS_SETTING_SHUFFLE`, `_REPEAT` | `0x27b5`, `0x27b9` | `0x27bd`, `0x27c1` | 2, 2 | V |
| `RAINBOS_SETTING_BACKLIGHT`, `_AUDIOBOOKS` | `0x27a3`, `0x27ab` | `0x27a4`, `0x27b3` | 1, 2 | V; `0x27a4` from one site only |
| `RAINBOS_SETTING_EQ`, `_SOUND_CHECK` | `0x27bd`, `0x283e` | `0x27c5`, `0x2846` | 1, 1 | V |
| `RAINBOS_SETTING_CONTRAST`, `_CLICKER` | `0x27b3`, `0x27e0` | `0x27bb`, `0x27e8` | 1, 2 | V |
| Browse screens' views (`list.c`) | `0x2610`, `0x260f`, `0x2612`, `0x260d` | not found | | P |
| Their count value IDs | `0x3304`, `0x3302`, `0x3305`, `0x3306` | the same | 1, 1, 1, 3; and `0x10ac58` holds `0x3304` as 3.1.1's `0xe04e0` does | V |
| Their rows' string IDs | `0x336c`, `0x336a`, `0x336d`, `0x336e` | `0x3374`, `0x3372` (1 of 2 sites), `0x3375`, `0x3376` | 2, 1, 2, 2 | V |
| `TITLE_ELEMENT`, `HEADER_VIEW` | `0x261f`, `0x261d` | not found, `0x264a` | 0, 1 | V for `0x264a` |
| Now Playing's title, artist, album, elapsed, counter (`Str`) | `0x3320`, `0x3321`, `0x3322`, `0x3323`, `0x3326` | `0x3324`, `0x3325`, `0x3326` (split 1:1 with `0x3325`), `0x3327`, `0x332a` | 2, 2, 1, 1, 3 | V |
| Show notes' title, length, description (`Str`) | `0x5001`, `0x5002`, `0x5004` | `0x5581`, `0x5582`, `0x5584`; the provider `0x7d7c4` takes `0x5581` to `0x5586` | provider read | V |
| List view kind, scrolling text class | `0x1700`, `0x3180` | the same | 16, 3 | V |
| Show notes view and screen, album view (Lyrics) | `0x3309`, `0x854`, `0x3313` | not found | | P |
| The core's string block (`FIRST_STRING_ID`) | `0x7a00`, unused on 3.1.1 | not checked | | P |

### Hardware the crash screen, the cache sync and safe boot touch

Counts are `ldr` literals in each image's code that load the address.

| Register | Used by | 3.1.1 | 1.2.1 | Mark | Note |
| --- | --- | --- | --- | --- | --- |
| Click wheel `0x7000c000`; the core uses `+0x100` to `+0x140` | safe boot, crash screen | 11 | 12 | V | the wheel interrupt is word for word 3.1.1's, `0x8000023a` included |
| Cache controller `0x6000c000`, `0xf0004000` | `core_sync_code` | 10, 1 | 10, 1 | V | `0xf000f044` is built from a base on both (R, Rockbox) |
| Microsecond timer `0x60005010` | core, crash | 3 | 3 | V | |
| CPU and COP control `0x60007000`, `0x60007004` | crash | 14, 5 | 17, 6 | V | |
| Interrupt disable `0x60004028`, `0x60004038` | crash | 2, 1 | 2, 1 | V | |
| Device enable `0x6000600c`; device reset `0x60006004` | core; crash | 1; 0 | 1; 0 | V; R | |
| I2S `0x70002800` | core, crash | 1 | 1 | V | |
| GPIO B, C and D (`0x6000d004` .. `0x6000d03c`, `0x6000d824`), processor ID `0x60000000` | safe boot, crash | 0 | 0 | R | the PP5020's, per Rockbox |
| Mono LCD bridge `0x70003000` | crash screen | 5 | 1 | V | 1.2.1 loads `0x70008a00` twice, the colour iPods' LCD bridge in Rockbox (R); the crash screen's 2-bit driver does not carry over |
| Backlight PWM `0x7000a010` | crash screen | 0 | 0 | R, P | how the Color's backlight is driven needs Rockbox's Color code and a player |

### Build constants

| `build.py` | 3.1.1 | 1.2.1 | Mark |
| --- | --- | --- | --- |
| `STOCK_SHA256` | `5b5ce4e5…8d58` | `98d3933b…5606` (0173) | V |
| `STOCK_IMAGE_LEN` | `0x356f14` | `0x523514` | V |
| `BASE`, the core's link address | `0x356f20` | `0x523520`, the stock length rounded up to 16 | V |
| `core.ld`'s ceiling | `0x390000` | `0x530000` | V |

## The checks 0175 asked for

All V, from the image, unless marked.

- **Shuffle bugs.** Both are there. The random index `0xc078c` and its generator `0xcf698` are 3.1.1's `0xa6e28`
  and `0xb491c` word for word apart from addresses, so Bug 2 (a seed of 0, `0x7fffffff` or `0x80000001` stalls the
  generator) is unchanged; its state is at `0x105b21ec` and the seeded flag at `0x105b21f0`. The album shuffle's
  inner loop at `0x451c4` is 3.1.1's `0x4b884` but for the `bl`, so Bug 3 is unchanged.
- **The WAV decoder's early stop.** `0x49fa4` holds `add r0, r0, r5` in a decoder `0x49f64` that matches 3.1.1's
  `0x4f05c` (24/24), so every WAV track still loses its last slot.
- **The four audiobook limits.** All four are there: the `mdhd` case refuses version 1 at `0x17c380`
  (`bne` to `0x17c3ec`, `mvn r0, #3`); the AAC seek and skip turn frames to ms through the truncated duration at
  `0x51e238` and `0x51db18`; the chapter reader divides by `timescale / 1000` at `0x150708`; and the chapter caps
  are `#127` at `0x1506e8`, `0x1506f4` and `0x17696c` and `#128` at `0x104444`.
- **The cached read at a file's end** (the fifth fix in `AUDIOBOOK_FIXES`). 1.2.1 rewrote it, in `0xd2c60`. It
  checks that the cache segment holding the position is filled before it copies, so the unfilled-copy half of the
  bug looks fixed. When the request reaches the end and no segment holds the position, the path from `0xd2dd8`
  reaches `ldr r1, [r7, #0xc]` at `0xd2efc` with `r7` possibly 0; whether the seek-into-the-last-block failure
  remains needs a run (P).
- **Apple's hidden `+0x93` shuffle mode.** There, read with `+0x92` at `0xf405c` (3.1.1's `0xd0b2c`) and
  `0x10d7e4` (`0xe26d4`), and passed to the album shuffle `0x44f0c`. The same six loads of `+0x92` and `+0x93`
  exist, at `0x7f520`, `0xf072c`, `0xf405c`, `0xf4060`, `0x10d7e4`, `0x10d7e8`.
- **Script 2120's binding.** There, as function `0x9f9`: `G[0xbb0].member[0xd1](arg0)`, then return true, the same
  code with renumbered operands. Start-up script `0x930` (3.1.1's 1928) binds `(2, 0x6e)` to it. Hold Menu's
  rewrite lands at `0x275cb0` and has to name 1868 as `0x8ee` and 1855 as `0x8e3`.
- **The podcast show notes screen for Lyrics.** The provider is there (`0x7d7c4`, 3.1.1's `0x750fc`), with its
  three getters' sites at `0x799c0`, `0x7986c` and `0x79918`. It answers `Str ` `0x5581` to `0x5586` where 3.1.1's
  answered `0x5001` to `0x5006`, and its string objects hold the UTF-8 pointer at `+4` (`0xe3018`). The view and
  screen IDs (`0x3309`, `0x854`) need 1.2.1's resource files (P).

## What prior art covered and what was new

| Source | 4G Color entries | Mark |
| --- | --- | --- |
| ipod-enhanced (MIT) | 0: its targets are the 4G mono 3.1.1 and the 5.5G 1.3; its README lists the 4G photo and color as unverified | R |
| Pixo Plus (MIT), iPod5.5Firm (GPL-2.0-or-later) | 0: mini 2G and Video only | R |
| `ipod-classic-firmware-research` `specs/iPod_4th_Gen_Color_11_1_2_1.md` | 0: task names and strings, no functions the core uses | V |
| This ticket | all of them: 225 code entries, 12 data, 10 fast-RAM, 6 image words, 14 script IDs, 15 resource rows, 10 hardware rows | V, P where marked |

## Differences that need more than new numbers

1. **Memory.** `core.ld` places `.bss` and `.noinit` after the image, below the statics. On the Color that space is
   51,936 bytes and the core needs 116,128 (below). The image fits; the rest has to go elsewhere, such as Apple's
   heap at boot, which the boot hook could ask for, or a fixed region past the statics. The crash record's SDRAM
   copy (`.noinit`, 288 bytes) must stay at a fixed address that survives a warm reset. Not decided here.
2. **The heap report** (`core.c`, `measure_heap.py`) reads 3.1.1's allocator's control block, regions and free
   list. 1.2.1's allocator is a pool object (`0x101354` to `0xb21d4` to `0xb1fb0`), so the report needs new research
   and code.
3. **`hook_unmount`'s stub** displaces `mov r0, #0` at `0xd8adc`, and 1.2.1's unmount loop has no volume register
   for the core to read.
4. **Resource and script IDs.** The core's `SETTINGS_MENU`, `list.c`'s `screens` table, `TITLE_ELEMENT`,
   `HEADER_VIEW` and the `G_` and `F_` IDs change, and so do constants `rainbos.h` gives extensions
   (`RAINBOS_STR_*`, `RAINBOS_SETTING_*`). The SDK has to carry them per model or translate them; 0181 decides.
   The IDs marked "not found" need 1.2.1's resource files read first.
5. **Object layouts.** The core uses one changed offset, the read-ahead cache object (`CACHE_OBJECT` `0xb64` is
   `0xb74`). Extensions use more: the engine's (`+4`), the scrolling text view's (`+0xd0`), the text view's draw
   flag, the string object's pointer, the library's flags (`+0x10`), the browse object's play flags (`0x91c` is
   `0x924`, and the object is in `r5` at `site_music_tick`).
6. **The crash screen** draws 2-bit pixels through the mono's LCD bridge. The Color needs an RGB565 driver for its
   220 x 176 screen through `0x70008a00`, and its backlight's (R, P).
7. **Long Names' sites** (`site_marquee_stepped`, `site_marquee_pause`) have no 1:1 counterpart: 1.2.1's marquee is
   simpler. That is the Long Names extension's port, not the core's; ticket 0259 gives the two names new sites (last
   section).
8. **The cached-read fix** has to be redone on `0xd2c60`, after a run shows what still fails.

## The core's size against the Color's growth room

Measured on the current core (`core/build.py --version 0.1`, 2026-12-13), against 0173's ceiling:

| | Bytes | Where it goes |
| --- | --- | --- |
| `.text` | 37,624 | appended to `osos` |
| `.rodata` | 3,936 | appended |
| `.data` | 44 | appended |
| **Loaded image** | **41,604** | `osos` grows by 41,616 on the mono (12 bytes of alignment) |
| `.bss` | 74,236 | RAM after the image |
| `.noinit` | 288 | RAM after `.bss` |
| **Everything after `osos`** | **116,128** | |

On the Color the image would start at `0x523520` and `.noinit` would have to end by `0x530000`: 51,936 bytes.

- **The image fits**, with 10,332 bytes to spare (`osos` grows by 41,616 of the 51,948 allowed, the same 12 bytes of alignment as on the mono).
- **Image, `.bss` and `.noinit` together do not**: 64,192 bytes over.
- The largest `.bss` items: the heap report's buffer 36,864; the long-audiobook chapter tables 12,308; the loaded
  extensions' records 5,856; the load log 4,096; edited menus 3,872; the crash screen's text 2,048 and its two
  stacks 2,048; strings and values 2,048. Even without the report buffer, `.bss` is 37,372 bytes, more than the
  10,332 left after the image.
- The port adds code: a colour LCD driver for the crash screen in place of the mono one (`crash.c` is 9,929 bytes
  of code now, its font and LCD driver included) and a heap report for the pool allocator. Each is likely a few
  KiB either way; the 10,332 spare bytes have room for them, but not for much else the core might grow by later.
- Extensions are not in this budget: the loader places them in Apple's heap (`build_ext.py` `BASES`). The Color's
  heap is about 1.6 MiB smaller than the mono's (statics), and its 77,440-byte frame buffer and the photo and
  artwork code take more (P for the figure).

## Cost of porting the core

Rough, for 0181. Days are working days for someone who knows the core, and do not include player time.

| Work | What it is | Size |
| --- | --- | --- |
| Symbol file and fix tables for 1.2.1 | `sdk/apple.ld` (125 entries) and `build.py`'s `HOOKS`, fixes and fast-RAM numbers, per model, from this table; expected bytes re-read from the image | 1 to 2 days, mechanical |
| Memory placement | move `.bss` and `.noinit` out of the 51,936-byte gap; check the crash record's fast-RAM and SDRAM copies on a player | 2 to 3 days, needs a player |
| Heap report | research 1.2.1's pool allocator and rewrite the report | 2 to 3 days, emulator or player |
| Resource and script IDs | read 1.2.1's resource files for the IDs not found; per-model constants in the core and the SDK | 2 to 3 days, plus 0181's SDK design |
| `hook_unmount` and the cache-object offset | one stub and one constant | under a day |
| Crash screen | RGB565 LCD driver and backlight for the Color | 2 to 4 days, needs a player |
| Cached-read fix | re-measure the end-of-file read on 1.2.1 and redo the fix | 1 to 3 days, needs a run |
| Tests | the core's tests run `Firmware-4.3.1.1` in rainbow-emu, which models the mono's LCD and memory; running them on 1.2.1 needs the emulator taught the Color | not measured here; likely the largest item |

So the core itself is about two to three weeks of work before player time and emulator work. Every fix it carries
applies to the Color, and 222 of its 225 code entries have a place in 1.2.1. The image fits the Color's growth room;
its working memory does not and has to move.

## What a player or the emulator has to settle

- Where the core's `.bss` and `.noinit` can live, and that the crash record at `0x40015200` survives and is not
  written by 1.2.1.
- The heap's start and size on 1.2.1, and the boot value of `0x4000601c`.
- The ATA device object's model and firmware offsets.
- The cached read at a file's end after a seek into its last block.
- The Color's backlight and LCD bridge for the crash screen.
- The resource IDs above that code does not name, and whether `0x7a00` is free (these need the resource files read, not a player).

## Since then: what running the core on 1.2.1 showed (ticket 0234)

Ticket 0234 built the core for 1.2.1 in this repository and ran it in rainbow-emu `--model color` (rainbow-emu's
ticket 0233). These findings come from those runs and from reading the image; V here means checked in the emulator
or the image, P that a player still has to confirm it.

- **The heap pool (V).** `[0x1054f1ec]` holds the pool `0x10552df0`, made by `0xff490` on first use. It keeps
  3.1.1's allocator's fields in one object: free bytes at `+0`, used at `+4`, allocations at `+8`, three regions
  of `{start, size}` from `+0xc`, the region count at `+0x24`, and the free list's head node at `+0x44`, its next
  pointer at `+0x48`. Blocks keep 3.1.1's size word. The first region is `0x3c00` bytes in the statics at
  `0x1054f1f0`. The second comes from `0x9f1d8`, which calls `0xff464(0x106ce2d0, 0x1931d30)` at `0x9f1fc`: the
  RAM from the statics' end to `0x12000000`. In the emulator, with the core, 22.8 MB is free at the parse driver
  and 2.5 MB once the menus are up; the read-ahead cache gets 74 blocks at 100 tracks, against 95 on 3.1.1.
- **The top of SDRAM (V, P).** Stock 1.2.1 wrote none of five watched words between `0x11fe8000` and
  `0x11fffffc` from reset to 3 s after the heap got its region. The core takes 96 KiB there for its `.bss` and ends
  the heap's region below it at `0x9f1fc`.
- **Opening for writing does not truncate (V).** `apple_open` reads its mode as bits: 1 read, 2 write, 4 append
  (a seek to the end through `0xe570c`); any of 2, 4 and 8 opens for writing and creates a missing file, but the old
  bytes past what is written stay. `0xbc2d4(vol, path)` deletes a file and returns 0; Apple calls it from
  `0xa88b0`. The core deletes each file before it rewrites it.
- **A missing folder (V).** `apple_opendir` of a missing `RainbOS\ext` returns no error, and the loader then finds
  no file in it.
- **Menus (V).** Music is Menu `0x2618`, nine items with Compilations hidden: Playlists, Artists, Albums,
  Compilations, Songs, Podcasts, Genres, Composers and Audiobooks. Audiobooks' action is function `0x9bf` (3.1.1's
  `0x812`); Composers' is `0x9d2` (`0x824`), its action word at image `0x26b170`. Settings is still Menu `0x278d`,
  15 items, whose value IDs are the address map's: Shuffle `0x27bd`, Repeat `0x27c1`, Backlight `0x27a4`,
  Audiobooks `0x27b3`, EQ `0x27c5`, Compilations `0x2847`, Sound Check `0x2846`, Clicker `0x27e8`; the Color has no
  Contrast item. The main menu's list is Menu `0x2513`, 25 items. `0x27a1` shows "On", so `RAINBOS_STR_ON` holds.
- **About (V).** The About screen's frame is 3.1.1's: the version at `sp + 4` and the counted string at
  `sp + 0x68`. "RainbOS Color 0.10" and "RainbOS Color safe" fit beside a whole "Version" label, so
  the shorter "RainbOS 0.10" does too.
- **The disk (V).** The ATA device object keeps the model at `+0x13` and the firmware revision at `+0x3b`, as on
  3.1.1: the core reads "TOSHIBA MK2004GAL" and "JC102A", and an iFlash adapter's names.
- **The crash record (V, P).** A record put in fast RAM at `0x40015200` at reset is still there when the parse
  driver starts, so 1.2.1's boot does not write it in the emulator. Whether a warm reset on a player keeps it is P.
- **The LCD (V).** 1.2.1 draws a frame by setting controller register `0x18` to 0, writing `0x60300` to the bridge
  at `0x70008a00`, setting the window in registers `0x12`, `0x13`, `0x15` and `0x16` through the port at
  `+0xc`, then sending blocks of 65,472 and 11,968 bytes by APB DMA channel 0. The crash screen sends the same by
  the CPU. The bridge's ready and FIFO bits are rainbow-emu's model (R, Rockbox's names), so the crash screen waits
  for them a bounded time (P).
- **USB (V in the emulator).** Plugged in, 1.2.1 answers the device descriptor with vendor `0x05ac`, product
  `0x1204`, so the USB identity is in the image after all; 0173 marked it R. A player confirms it (0193).
- **Disk mode's unmount (V).** `0xd8ad8`'s retry loop goes back to `0xd8adc`, the `mov r0, #0` the map named, so
  a hook there would run every millisecond of a retry. The core takes the function's first instruction, `push {r3,
  lr}`, instead; extensions' unmount notices run once.

## Since then: the fixes for Apple's bugs on 1.2.1 (ticket 0235)

Ticket 0235 ported RainbOS 4G's fixes to 1.2.1 and ran each one's test in rainbow-emu `--model color` on stock
1.2.1 and on the core. Every bug the map listed is in 1.2.1 and fails its test on stock; none was found absent. V
means checked in the emulator or the image, P that a player still has to confirm it.

- **Shuffle Bug 2 (V).** Forced to a seed of 0 through `0x5e8`, the timer read `0xa9158` branches to, stock 1.2.1
  swaps one song of 40 with the word past the end of the list, so the list it plays loses a song and holds a
  pointer that is not a track. The core's rewrite at `0xc0798` plays all 40, shuffled.
- **Shuffle Bug 3 (V).** With the hidden `+0x93` flag set at `0xf405c` and the random state 0x1e3779b1, stock's
  inner album shuffle loses 8 songs of 40 and plays 8 twice, as 3.1.1 does with the same state. The core's rewrite
  at `0x451c4` plays every song once, each album together. Shuffle Songs and Shuffle Albums build the same lists
  on the core as on stock.
- **The WAV early stop (V).** Stock 1.2.1 stops every WAV song 1,152 frames short; with `0x49fa4` rewritten the
  core plays each to its end and is otherwise sample for sample stock's.
- **The EQ (V).** 1.2.1's preset table (image `0x1c63a8`) and filter records (`0x4febb8`) are byte for byte 3.1.1's,
  and R & B clips a -6 dBFS 100 Hz tone on stock. With the pre-cut hook at `0x13d054` nothing clips under any
  preset. The fast EQ plays Apple's samples, clipped ones included, and saves 1.34 million CPU instructions a
  second under R & B and 1.24 million under Bass Booster.
- **The four audiobook limits (V).** Stock 1.2.1 refuses the version 1 books, moves a reopened book's bookmark back
  about 37 s each time, and keeps 127 chapters; the core fixes each at the map's sites.
- **The cached read at a file's end (V).** The map left this open: 1.2.1 rewrote the read (`0xd2c60`), but its
  test of a request that reaches the end, from `0xd2dc4`, still sends it to the copy from the cache, filled or not.
  Resumed a minute before the end, stock 1.2.1 does not start the 26 h 44.1 kHz stereo book and stops the 14 h
  44.1 kHz mono and 4 h 44.1 kHz stereo books early. The core branches from `0xd2dc4` to `ab_cache_read`, which reads
  from the disk unless the segment at the position is filled to the end; one at or past the end goes to
  `0xd2ee0`, which returns 5, 1.2.1's end of file. Every 44.1 kHz book then plays to its end.
- **The Now Playing list (V).** `0x795cc`, `0x673f0` and `0x2de14` are 3.1.1's functions with the same list object.
  The fix saves 20.0 bytes a track in Shuffle Songs (73.6 against 53.6) and 16.0 in order, read from the pool's
  free bytes at `0x10552df0`.
- **22.05 kHz audio in the emulator (V for the emulator, P for a player).** In rainbow-emu, 22.05 kHz books play
  twice as fast on stock 1.2.1 and on the core. The emulator's I2S plays 44,100 frames a second whatever the
  firmware sets, and 3.1.1 plays the same books at their speed in RainbOS 4G's same test, so 3.1.1 must convert
  22.05 kHz audio in software and 1.2.1 must hand it to the I2S as it is, presumably with the codec set to 22.05 kHz,
  which rainbow-emu does not model. Not checked in the code. The tests time playback on 44.1 kHz books.
  Ticket 0264 checked it: 1.2.1 writes the WM8975's R8 `0x77`, 22.05 kHz, when a 22.05 kHz book or WAV starts and
  `0x63`, 44.1 kHz, for 44.1 kHz audio (V, the emulator's codec log); 3.1.1 writes only `0x63`. rainbow-emu now plays
  the I2S at R8's rate, and `test_audiobooks.py` checks the 4 h 22.05 kHz books play at their own speed.

## Since then: the browsing extensions (ticket 0237)

Found in rainbow-emu `--model color` with the core, over GDB and through a scratch extension's log, and by reading the
image beside 3.1.1's. V as above.

- **Lists (V).** Opening Artists calls `apple_title_save` and `apple_title` with element `0x264c` (3.1.1's `0x261f`)
  and `apple_list_header` with `0x264a` (`0x261d`). A list the core opened showed on view `0x263d` (Artists'
  screen, 3.1.1's `0x2610`), and one opened over it on `0x263c` (Albums', `0x260f`); Genres' and Playlists' are
  likely `0x263f` and `0x263a` by the same `+0x2d`, not seen. The list's `+0x20` and `+0x24`, the view's ID at
  `+0x1c`, the controller's level at `+0x104` with the level under it at `+4` and its on-enter handler at `+8`, the
  counts' fields `+0x150c`, `+0x1504`, `+0x1510` and `+0x1514`, the browse object's `+0x48` notice, and the
  manager's On-The-Go `+0x48`, filter `+0xa78` and order `+0xa74` are 3.1.1's. The browse rows' strings are
  `0x336f` (Songs), `0x3372` (Albums), `0x3373` (Composers), `0x3374` (Artists), `0x3375` (Genres), `0x3376`
  (Playlists): 3.1.1's plus 8.
- **Script IDs (V).** Paired in `TCmd` `0x2380` by header and bytecode: Artists' action and handlers `0x9eb` to
  `0x9f0` (3.1.1's `0x83a` to `0x83f`), Now Playing `0x986` (`0x7dc`), the time bar `0x999` (`0x7ee`, 158 bytes of
  code against 144), the show notes `0xa04` to `0xa07` (`0x853` to `0x856`), the podcast test member `0x141`
  (`0x139`); the show notes' view is `0x330a` (`0x3309`). Lyrics' five script words sit at the same offsets in their
  functions as on 3.1.1, all word-aligned: `0x27425c`, `0x27611c`, `0x276120`, `0x276184`, `0x276188`.
- **The browse object (V).** With a podcast playing, the show notes' provider is at `+0x19dc` (3.1.1's `+0x19b4`)
  and the podcast flag, the byte the podcast test member reads, at `+0x19e0` (`+0x1999`); the title is at `+0x28`.
  The music tick has the browse object in r5. The show notes' length getter loads r4 with a constant on the way to
  its site when an item has no length, so the provider is `r5 - 0x50` there; the string objects hold their text at
  `+4`. The show notes leave out an empty release date line.
- **The list view (V).** 1.2.1's list view has a word more before `+0x78`: the visible rectangle, the cursor, the
  first row, the row count, the direction and the wheel accelerator are at `+0x7c`, `+0x94`, `+0xa0`, `+0xa4`,
  `+0xa8` and `+0xe8`; the content rectangle at `+0x58` and the vtable slots `+0x24`, `+0x60` and `+0x120` are
  3.1.1's. The accelerator's multiplier, moved positions and slowest speed are at its `+0xc`, `+0x10` and `+0x28`.
- **Timers (V in rainbow-emu, P on a player).** A timer `apple_timer_init` sets up in an extension's memory never
  sent its `'time'` event when named by its address in the alias at 0, where extensions are linked; named through
  SDRAM's window, `0x10000000` up, it did. Quick Scroll's letter mode ends by such a timer.
- **Preferences (V).** The word `0x1054eaa0`, 3.1.1's `0x103c99a8`, is still 0 at 25 s with nothing played; it is
  set by the first play. The audio object it leads to is at `0x11ef433c` on a FAT32 testlib disk with Chapters and Up
  Next loaded; its position at `+0x2778` is stored by the seek `0xc36ec` at `0xc3794`, as on 3.1.1.
- **Now Playing's counter** is `0x332a`, as the table says, and its frame keeps the view at `sp + 0x428`: 1.2.1's
  string provider pushes one register more and reserves 4 bytes less.

## Since then: the playback extensions on 1.2.1 (ticket 0236)

Gapless, Custom EQ, Crossfeed, Mono Audio and Volume Limit build for the Color from rainbos-extensions; the names
they needed are in [sdk/apple.ld](../../sdk/apple.ld)'s ticket 0236 block. V means checked against Apple's code side
by side with capstone and in rainbow-emu; P needs a player.

- **Gapless's engine (V).** Every engine field from `+0x1000` on is 4 bytes further on: the output queue at `+0x2e84`,
  the running flag `+0x1944`, the decoder-output counters `+0x194c` to `+0x195c` and `+0x1964`, the command byte
  `+0x1318` and its arguments from `+0x131c`, the start mode `+0x2998`. The command numbers (5 play, 3 nothing,
  `0x1a` EQ flags, `0x1f` EQ preset) and the output queue's fields (`+0x60`, `+0xdc`, `+0xe8`, `+0x678`) are 3.1.1's;
  1.2.1 has one command more, `0x32`. The track set-up stores `sl`, not `r0`, into the running flag at `0x1514c0`.
- **1.2.1 sets up every track as for another decoder (V).** The track set-up writes 1 to the engine's `+0x34`
  (`0x1514c8`), and while it is 1 the next track's set-up takes the other-decoder path even for the same decoder
  (`0x150f0c`), which stops the output (`0x1a43b4`). 3.1.1 has no such word and reuses the decoder. Gapless clears it
  when it arms a handoff and puts it back when a key cancels one; with it cleared, the joins are seamless and
  MP3 and AAC trim as on the 4G. Why 1.2.1 resets the decoder each track is not known (P: listen for a click or a
  decoder fault at the joins on a player).
- **Two codec drivers (V).** `0x1af130` is 3.1.1's WM8975 register write `0x160478`, same fields; `0x1af0b0`, beside
  it, keeps `0x3a` registers at `+0x74` for another codec. rainbow-emu's Color is a WM8975, as Rockbox drives the
  Color; Volume Limit's tests pass through `0x1af130`. Which a real Color or Photo runs is a player's question (P).
- **Preferences and EQ (V).** The volume ceiling moved from preferences `+0xb48` to `+0xb58`. The EQ filter table
  word `0x105b556c` holds the second table, `0x105331a8`, 55 records with record 0 empty, as 3.1.1's; the count word
  is `0x1053290c`. Settings' About row is value `0x25a7` (3.1.1 `0x25ae`); its arrow shows on Custom EQ's row.
  Preferences keep the EQ name at file offset `0x8ea`, as on 3.1.1 (the player's clear at `0x4499c` reads `0x8f2`).
- **The preferences word.** `apple_preferences`, `0x1054eaa0`, reads 0 until something plays (ticket 0237, V over
  GDB); Gapless reads it only while a track plays.

## Since then: Album Mix and Long Names (ticket 0259)

Found in rainbow-emu `--model color` with the core, through a scratch extension's log, and by reading the image beside
3.1.1's. V as above; P needs a player.

- **Album Mix (V).** `site_shuffle_albums`, `0xf4060`, is `ldrb r2, [r0, #0x92]`, right after `0xf405c` loads the
  hidden flag, the settings' `+0x93`, into r3, as at 3.1.1's `0xd0b30`; the extension's handler sets r3 there
  unchanged. Read over GDB at `0x44f6c` and `0xf406c` as the core's `test_shuffle.py` reads them, with the random
  state 0x1e3779b1, Album Mix On builds the same list as the hidden flag set by hand: every album together, its
  songs shuffled, all 40 songs once. With Album Mix Off, Shuffle Albums and Shuffle Songs build stock's lists.
- **1.2.1's lists already scroll their highlighted row (V).** Every music list View, `0x3301` to `0x3309` and
  `0x330e`, holds two list records of 76 bytes, class `0x1780`, against 3.1.1's one: the plain row and a highlighted
  row whose label is the scrolling text view, class `0x3180`, with Playlists' timing on 3.1.1: a step of 8 px every
  140 ms, 1.25 s at the start and a 25 px gap. Read for Artists (rows `-0x106` plain, `-0x107` scrolling), Albums
  (`-0xfd`, `-0xfe`), Composers, Genres, `0x3308` and `0x3309`; Songs' highlighted row scrolls on stock in Long
  Names' test. Now Playing's title, View `0x3320`, steps 4 px after 5 s. So the resource half of
  Long Names, which gives 3.1.1's lists that second record, has nothing to do on 1.2.1, and stock 1.2.1 already
  runs a long name past in the highlighted row as a ticker.
- **The marquee (V).** The step `0xe44b0` (3.1.1's `0xc42e8`) subtracts the step from the offset at `+0x1bc`, and
  when the name and the gap have gone by, `[r0, #0x1c4]` negated, puts it back to 0 and sets the pause byte `+0x1f4`;
  it reads no frame, has no pause partway and no test for the end, and ends in `b 0xa50fc` at `0xe44dc`, which a
  hook cannot displace. The timer's handler at `0x8b500` clears the pause byte, steps through the view's vtable
  `+0xe8`, then calls the pause function `0xf7388` (3.1.1's `0xd2a78`) with the byte; text set anew (`0x5a898`) and
  the reset `0xf396c` call it with 1. `0xf7388` reads the view's frame with `0xaec48` (3.1.1's `0x9868c`, the same
  instructions) into `sp + 4`, returns if the name fits, and times a pause with `[r4, #0x1b4]` at `0xf73d8`, the
  only load of the start pause there, whatever the offset: 3.1.1's `* 3 / 10` partway is gone with the partway pause.
- **Long Names on 1.2.1 (V).** Two new sites under rainbos-4g's names, in `sdk/apple.ld`:
  `site_marquee_stepped` at `0xe44c0`, `ldr r2, [r0, #0x1c4]`, after the step has stored the offset (r0 the view,
  r1 the offset), and `site_marquee_pause` at `0xf73d8`, `ldr r1, [r4, #0x1b4]` (r4 the view, its frame at
  `sp + 4`); and `apple_view_frame`, `0xaec48`. The extension's Color code knows a list row's view by its 140 ms,
  8 px and 25 px. After a step it reads the frame and, as on the 4G mono, stops the name with its end at the right
  edge and sets the pause byte, and after the pause there puts the offset back to 0 with the byte set, which pauses
  for the start pause; elsewhere it sets the byte after each 90% of the view's width while more than the gap is
  left, as 3.1.1's step does. Since Apple's own wrap never comes once the name stops at its end, Apple's test after
  the site finds nothing to do. Before each pause it writes the pause it wants into `+0x1b4`, which Apple then
  loads: 1.25 s at the start and at the end, 840 ms partway. The times measured in rainbow-emu on Songs' long
  title are the 4G mono's: 1.25 s at the start, 8 px each 140 ms, 840 ms at 184 px, the end at 204 px for 1.26 s,
  back to the start for 1.26 s. Nothing else hooks either site.
- **Uncertain (P).** That a player's 1.2.1 draws the rows as rainbow-emu does, and the feel of the pauses.
