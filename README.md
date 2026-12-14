# RainbOS Color

RainbOS is firmware for the iPod 4th generation with a colour screen: the iPod photo and the iPod with color
display, U2 edition included. It keeps Apple's own software for that iPod, RetailOS 1.2.1, so the menus, syncing
and playback you know stay the same, and lets you add features, each one a file you can add or remove without
rewriting the iPod's software again.

RainbOS Color is new. Version 0.1.0 runs in the emulator; no one has installed it on a player yet (ticket 0193),
and the installer learns the 4G Color in ticket 0186. For the 4G with a black-and-white screen, see
[RainbOS 4G](https://github.com/rainbos-ipod/rainbos-4g).

## In every install

- **Safe start.** To run RainbOS with no features, hold Menu and Play from the reset until the menu shows. About
  then reads RainbOS safe.
- **A crash screen.** If a feature crashes, the iPod names it on a screen of its own, in red and white, and leaves
  it out at the next start, instead of restarting over and over.
- **About** reads RainbOS and its version in place of Apple's 1.2.1.
- **Fixed EQ.** Apple's EQ presets clip loud music; RainbOS lowers each preset by its boost, so none clips.
- **Faster EQ.** The same sound as Apple's EQ for about a third less of the CPU's work.
- **Long audiobooks.** Books too long for Apple's player now open. The position no longer drifts. A book can list
  1,024 chapters, and a book resumed near its end plays to the end.
- **Shuffle fixes.** Shuffle no longer loses a song when its random numbers stall, and shuffling songs within albums
  plays every song once.
- **Bigger libraries in Now Playing.** Shuffle Songs takes 20 bytes a song less of the iPod's memory.
- **WAV files play to the end.** Apple's player cut the last 26 milliseconds of every WAV track.

## Go back

To start RainbOS without any features, for example if a feature misbehaves, hold Menu and Play while the iPod
starts.

# For developers

This repository holds the RainbOS Color core, its extension SDK, the example extension hello, the core's tests and
the 4G Color's research notes. It is set up as [rainbos-4g](https://github.com/rainbos-ipod/rainbos-4g) is, and
uses the same shared tools from [rainbos-tools](https://github.com/rainbos-ipod/rainbos-tools), checked out beside
it, under the model id `ipod-4g-color`. The extensions live in
[rainbos-extensions](https://github.com/rainbos-ipod/rainbos-extensions); those that list `ipod-4g-color` have Color
suites there. The tests
run in [rainbow-emu](https://github.com/rainbos-ipod/rainbow-emu) with `--model color`.

## Building

The core and extensions are C and assembly built with Apple's clang for ARM7TDMI (`--target=arm-none-eabi`), with
`ld.lld` and GNU binutils for `arm-none-eabi`, on a Mac. Every build reads Apple's firmware, `Firmware-11.4.2.1`,
from inside `iPod_11.1.2.1.ipsw`, which Apple still serves; the iPod photo's `iPod_5.1.2.1.ipsw` holds the same
bytes as `Firmware-5.4.2.1` ([the firmware layout](docs/research/4g-color-firmware-layout.md)). Apple's files never
go into this repository.

```sh
cd ~/code
git clone https://github.com/rainbos-ipod/rainbos-color
git clone https://github.com/rainbos-ipod/rainbos-tools
cd rainbos-color
curl -O https://secure-appldnld.apple.com/iPod/SBML/osx/bundles/061-2694.20060912.ipDcD/iPod_11.1.2.1.ipsw
unzip iPod_11.1.2.1.ipsw Firmware-11.4.2.1
T=../rainbos-tools
python3 core/build.py --stock Firmware-11.4.2.1                     # the core alone, into build/core
python3 $T/build_ext.py --model ipod-4g-color --firmware . --stock Firmware-11.4.2.1 extensions/hello
python3 $T/release.py --model ipod-4g-color --firmware . --tag v0.1.0 --stock Firmware-11.4.2.1 --core-only
```

`release.py` writes `build/release`, with the core's patch and `rainbos-color-manifest.json`, whose compatibility
target is `ipod-4g-color` and whose `about` is "RainbOS 0.1", what About shows; the manifest's fields are rainbos-4g's
[release manifest](https://github.com/rainbos-ipod/rainbos-4g/blob/main/docs/release-manifest.md). Without
`--core-only` it also builds hello and every extension whose `models` lists `ipod-4g-color`, and keeps their
versions in `tools/release-record.json`. A `vX.Y.Z` tag runs the same through `.github/workflows/release.yml`,
which needs the `RAINBOS_STOCK_URL` secret to point at `Firmware-11.4.2.1`.

## Testing

The tests boot the core in rainbow-emu on testlib disks. They need a rainbow-emu built from a checkout that has
`--model color`, testlib built in rainbos-tools, and Apple's firmware, found through `RAINBOW_EMU` and
`RAINBOW_STOCK` (by default `../rainbow-emu/target/release/rainbow-emu` and
`~/ipod-research/4g-color/stock/x-iPod_11.1.2.1/Firmware-11.4.2.1`):

```sh
(cd ../rainbow-emu && cargo build --release)
(cd ../rainbos-tools/testlib && cargo build --release)
python3 tools/regress.py          # every suite: core/test_e2e.py, core/test_crash.py, core/test_memory.py
```

[core/README.md](core/README.md) describes the core, what differs from RainbOS 4G's and each test.

## Research

- [The 4G Color's firmware layout](docs/research/4g-color-firmware-layout.md): the restore images, the firmware
  area and the draft model entry (ticket 0173).
- [The core's address map on the 4G Color](docs/research/4g-color-core-address-map.md): every address the core
  uses, in 1.2.1, and what running the core in the emulator showed (tickets 0178 and 0234).

## License

GPL-3.0, as RainbOS 4G; see [LICENSE](LICENSE).
