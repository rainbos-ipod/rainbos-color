# The RainbOS Color core

The core is the part of RainbOS written into Apple's firmware image, here RetailOS 1.2.1 on the iPod 4G Color and
Photo. It is RainbOS 4G's core (rainbos-4g's [core/README.md](https://github.com/rainbos-ipod/rainbos-4g/blob/main/core/README.md)
describes each part at length), ported by ticket 0234 to the addresses of
[the address map](../docs/research/4g-color-core-address-map.md). It does these things:

- **Safe-boot check.** When the database parse driver `0xf7e9c` starts, the core asks the click wheel for the
  buttons held now and reads the buttons Apple's click wheel driver holds at `0x105b20c4`. Menu and Play both held
  in either one mean a safe boot, and the loader loads nothing.
- **Extension loader.** It loads every `.rbx` file in `RainbOS\ext\` and logs what it loaded or refused to
  `RainbOS\load.txt`, with the same checks and the same API, 1.8, as RainbOS 4G.
- **Strings, menu items and Settings items** that extensions register, through Apple's resource lookup `0x7dc58`.
- **Audio stages** on the output worker's DSP chain `0x150b84`, and **the unmount notice** as disk mode unmounts the
  data volume, `0xd8ad8`.
- **One file read** of `RainbOS\hello.txt`, and **the disk type**, from the ATA device object at `*0x105f0508`.
- **Heap report.** `RainbOS\heap.txt`, as on the 4G, read from 1.2.1's heap pool (below).
- **About.** The Version row reads `RainbOS <version>`, or `RainbOS safe` after a safe boot, as on every model,
  from the hook at `0x7f720`; the model's name is in the release's manifest. The label "Version" stays whole beside
  a version of up to 4 characters.
- **Crash screen**, in colour (below).
- **Fixes for Apple's bugs** (ticket 0235), each as RainbOS 4G's core makes it, at 1.2.1's addresses, which 1.2.1
  still needs every one of:
  - **Shuffle fixes.** `SHUFFLE_FIXES` in [build.py](build.py) rewrites the album shuffle's inner loop at `0x451c4`
    (Bug 3: songs swapped across albums, some played twice and others never, in the hidden mode that shuffles
    songs within albums) and the random index's seeding at `0xc0798` (Bug 2: a seed of 0, `0x7fffffff` or
    `0x80000001` stalls the generator one past the end of the list).
  - **WAV fix.** `WAV_FIXES` turns the add at `0x49fa4` into `mov r0, r0`, so the decoder `0x49f64` plays each WAV
    track's last 1,152 frames.
  - **EQ pre-cut.** As the EQ loader `0x13cf1c` fills the EQ block at `0x40000f98`, `hook_eq_precut` at `0x13d054`
    has [eq.c](eq.c) lower the preset's software stages by their peak gain, so no preset clips.
  - **Fast EQ.** The EQ veneer's literal at `0xf55c` points at `core_eq_run`, and [eqfast.S](eqfast.S)'s filter
    passes replace Apple's EQ code in fast RAM at `0x40000314` and `0x400008b0`: Apple's samples for about a
    third fewer CPU instructions.
  - **Long audiobook fixes.** `AUDIOBOOK_FIXES` and the routines at the end of [hooks.S](hooks.S): version 1 `mdhd`
    (`0x17c380`), exact seek and skip positions (`0x51e238`, `0x51db18`), chapter times at any timescale
    (`0x150708`), up to 1,024 chapters in three tables of the core's `.bss`, and the cached read at a file's end
    (`0xd2dc4`), which 1.2.1 rewrote but did not fix.
  - **Now Playing list fix.** `NOW_PLAYING_FIXES` branches over the first instruction of `0x795cc`, `0x673f0` and
    `0x2de14` to [now_playing.c](now_playing.c), so Shuffle Songs costs 20 bytes a track less.
  - **IDE DMA 16-byte alignment fix.** `IDE_DMA_FIXES` changes `tst r0, #3` to `tst r0, #15` in
    `IdeBlockDevice::read` (`0xd56a0`) and `IdeBlockDevice::write` (`0x11501c`), routing non-16-byte-aligned
    transfers (such as HFS+ 512-byte sector buffers) through Apple's PIO fallback while keeping 16-byte-aligned
    transfers on DMA (tickets 0293 and 0295).

  The address map's last section has what the runs showed.

## What differs from RainbOS 4G's core

- **Extension lists and Options** (API 1.3 and 1.8, [list.c](list.c), ticket 0237) are RainbOS 4G's code with
  1.2.1's IDs: Apple's Artists, Albums, Genres and Playlists screens are views `0x263d`, `0x263c`, `0x263f` and
  `0x263a`, their rows' strings `0x3374`, `0x3372`, `0x3375` and `0x3376`, the title element `0x264c` and the header
  `0x264a`, found in rainbow-emu as Artists opens and as the core opened a list and a list over it (the Genres and
  Playlists views follow the same `+0x2d` and were not opened). The counts' fields, `+0x48`'s notice and the manager's
  On-The-Go word are 3.1.1's. The core hooks Apple's Artists count at `0x10ac14` and its hold-Select add at
  `0xcc57c`, as on the 4G.
- **Where the core lives.** Apple's statics begin at `0x530000`, 51,948 bytes past `osos`'s stock end, against
  233,708 on the 4G mono. The core's code fits there: it is linked at `0x523520` and is 33,692 bytes in a
  developer build, with its `.noinit` crash record after it, 33,976 bytes in all. Its working memory does not:
  `.bss` is 61,680 bytes, 36,864 of them the heap report's buffer, and code and `.bss` together would need 95,656
  of the 51,936 bytes. Placing `.bss` in Apple's heap at boot would not do,
  because Apple's resource and script lookups call the core before the parse driver runs, and the crash screen's
  stacks must exist from the reset. So [core.ld](core.ld) links `.bss` at the top of SDRAM, 96 KiB from
  `0x11fe8000` to `0x12000000`, through the window at `0x10000000` that Apple's data uses. 1.2.1 gives its heap
  the RAM from the end of its statics to `0x12000000` at `0x9f1d8`, which calls `0xff464(start, bytes)` at
  `0x9f1fc`; `core_heap_region` ([hooks.S](hooks.S)) takes that call and ends the region at `__core_ram_start`.
  The heap loses 96 KiB of about 25 MB. Stock 1.2.1 writes nothing there before that call in the emulator, and
  the first hook to run zeroes `.bss`.
- **The heap report.** 1.2.1's allocator is a pool object at `[0x1054f1ec]`, holding the free and used bytes, the
  allocation count, the regions and the free list that 3.1.1 kept in separate places. The report reads the same
  figures from it. Its regions are the pool's 15 KiB in the statics and the heap proper.
- **Writing files.** 1.2.1's open for writing creates a missing file but does not truncate one, so the core
  deletes each file it rewrites first, through `apple_delete` (`0xbc2d4`), in `core_open_new`.
- **The unmount hook** takes the function's first instruction, `push {r3, lr}`, as a `b`, since 1.2.1's retry
  loop runs back through the instruction after it.
- **The crash screen** draws 220 by 176 pixels in RGB565 through the colour LCD bridge at `0x70008a00`, with the
  sequence 1.2.1 uses: controller register `0x18`, the bridge's control word, the window, then two blocks of
  pixels, which the CPU writes instead of DMA. The first line, "RAINBOS STOPPED", is white on a red band; the rest
  is black on white, 11 pixels a line. It stops APB DMA channel 0 first, which feeds the bridge on 1.2.1. The
  backlight, the record in fast RAM at `0x40015200` and the rest are the 4G's. The bridge's ready bits are waited
  for a bounded time, so the screen cannot hang on them; whether a player needs more is ticket 0193's.

## Build and test

```sh
S=~/ipod-research/4g-color/stock/x-iPod_11.1.2.1/Firmware-11.4.2.1
python3 core/build.py --stock $S [--version 0.1]
python3 ../rainbos-tools/build_ext.py --model ipod-4g-color --firmware . --stock $S extensions/hello
python3 core/test_e2e.py
python3 core/test_crash.py
python3 core/test_memory.py
python3 core/test_shuffle.py
python3 core/test_eq.py
python3 core/test_eq_speed.py      # counts instructions with research/0235-eq-cost, if built
python3 core/test_audiobooks.py
python3 core/test_now_playing_list.py
```

`build.py` compiles `core.c`, `eq.c`, `list.c`, `now_playing.c`, `crash.c`, `audio.c`, `hooks.S`, `eqfast.S` and
`crash.S` with the flags in rainbos-tools' `toolchain.py`, links them with `ld.lld` against
[sdk/apple.ld](../sdk/apple.ld), refuses any instruction outside ARMv4T, and writes `build/core/rainbos-core.json`,
the installer's patch: the core appended to `osos`, a branch at each site in `HOOKS`, and the fixes' rewrites, each
write carrying the SHA-256 of the stock bytes it replaces, so the patch holds no Apple bytes. `--stock` checks the
sites against Apple's binary too.

The installer has no model entry for the 4G Color until ticket 0186, so the tests build the firmware area with
[area.py](area.py), which follows the installer's rules: the writes checked against the stock `osos`, `osos` grown
and its byte sum rewritten, and `aupd` moved to `0x534600`, the draft entry's `moved_aupd_offset`. With the draft
entry compiled in, `rainbow-installer build` gave the same bytes from the 0.1.0 release's patch.

- `test_e2e.py` boots the core on 100-track testlib disks: safe start with Menu and Play held from the reset,
  hello loading and showing Hello in About, each refusal the loader makes, the report and its ticks, the logs of
  the boot before kept as `heap1.txt` and `load1.txt`, an extension function behind Music > Composers
  ([test-menu](test-menu)), hello's item at the end of Music in English and French, an extension's Settings item
  showing Off and On ([test-setting](test-setting)), the unmount notice as a computer takes the player over USB
  ([test-unmount](test-unmount)), nothing written on USB power, and About on stock (1.2.1), on a developer build
  (RainbOS dev) and on a release build (RainbOS 0.1). Screens are compared by SHA-256 of pixels from
  runs checked by eye.
- `test_crash.py` crashes the player with [crash-test](crash-test) five ways, an undefined instruction and a data
  abort in the extension on the CPU, one as it loads, one on the COP and one in Apple's code, reads the crash
  screen's text back with its font and colours, checks the record over GDB and that a button restarts the player,
  then boots the disks again with the record put back to check `crash.txt`, `skip.txt` and that a changed file
  loads again.
- `test_memory.py` checks that the core tells an iFlash adapter from the Toshiba hard disk and leaves Apple's
  read-ahead cache its 74 blocks.

Each fix's test runs stock 1.2.1, or the core without the fix, beside the core, and shows the bug on the one and not
on the other:

- `test_shuffle.py` boots stock and the core on a 40-track library, sets Settings > Shuffle, starts Shuffle Songs,
  and reads over GDB the list the album shuffle `0x44f0c` starts from and the list it builds. Songs and Albums build
  the same lists on both. With the hidden `+0x93` flag set as the shuffle starts, stock loses 8 songs and the core
  keeps every album together with its songs shuffled; with the seed read made to answer 0, stock loses a song and the
  core shuffles all 40.
- `test_eq.py` is RainbOS 4G's: 73 recordings of 100 Hz, 1 kHz and 10 kHz tones under each EQ row. R & B clips on
  stock and nothing clips with the core; every preset keeps its shape; with EQ off the core plays stock's samples and
  the 1,152 frames stock loses at the end of each WAV song.
- `test_eq_speed.py` checks that the fast EQ plays Apple's samples under Off, Bass Booster, Classical and R & B,
  clipped ones included, and from SDRAM when fast RAM does not hold its passes, and counts CPU instructions with
  [research/0235-eq-cost](../research/0235-eq-cost) (`cargo build --release` there): R & B and Bass Booster cost at
  least 1.2 and 1.0 million fewer a second. RainbOS 4G's Custom preset run waits for Custom EQ on the Color.
- `test_audiobooks.py` is RainbOS 4G's on testlib's long audiobook set, with the disk scripts in
  [audiobooks](audiobooks) from rainbos-4g's research/0052-audiobooks. 1.2.1 sends 22.05 kHz audio to the I2S as
  it is and sets the codec's rate, which rainbow-emu models from ticket 0264 on; a run checks that the 4 h 22.05 kHz
  books play at their own speed.
- `test_now_playing_list.py` plays Shuffle Songs, Songs, Albums and Repeat All on 1,000 and 5,000 tracks with and
  without `NOW_PLAYING_FIXES`, reads free heap from 1.2.1's heap pool and "n of N" off Now Playing. RainbOS 4G's
  Up Next run waits for Up Next and Options on the Color (tickets 0236 and 0237).

RainbOS 4G's tests of every extension's memory and USB with every extension loaded wait for the tickets that bring
those to the Color. The lists and Options are tested by the browsing extensions' Color suites in rainbos-extensions
(Up Next's, Chapters' and Album Artists').
