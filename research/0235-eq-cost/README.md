# 0235 EQ cost

`eq-cost`, a small program on the rainbow-emu library that drives the 4G Color through a list of steps and counts
the instructions each core retires over a stretch of playback. `core/test_eq_speed.py` uses it to show that the
fast EQ costs the CPU less than Apple's. It does what rainbos-4g's `research/0048-audio-path/probe` does with
`run` and `measure`, for `--model color`, which that probe's rainbow-emu revision predates.

```sh
cargo build --release
target/release/eq-cost --firmware area.bin --disk long.img --out out --do wait:10000 --do press:select \
  --do turn:19 ... --do measure:5000:play
```

It is pinned to rainbow-emu `fb36df5`, main when ticket 0235 ran, read from the
checkout at `~/code/rainbow-emu`. Nothing it builds is committed.
