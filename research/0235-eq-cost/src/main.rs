//! Counts the instructions each core of the 4G Color retires while it plays, for core/test_eq_speed.py (ticket
//! 0235). It does what rainbos-4g's research/0048-audio-path probe's `run` and `measure` do, on the Color.
//!
//! eq-cost --firmware <file> --disk <img> --out <dir> --do <step> ...
//!     Steps: wait:<ms>, press:<button>, turn:<clicks> (each as that probe's) and measure:<ms>:<label>, which runs
//!     <ms> of virtual time and writes <label>.busy.txt: the I2S frames played and each core's instructions.

use std::fmt::Write as _;
use std::path::PathBuf;

use rainbow_emu::board::Model;
use rainbow_emu::ctx::Core;
use rainbow_emu::devices::opto::Button;
use rainbow_emu::system::{Config, Stop, System};

fn num(s: &str) -> u64 {
    match s.strip_prefix("0x") {
        Some(h) => u64::from_str_radix(h, 16),
        None => s.replace('_', "").parse(),
    }
    .unwrap_or_else(|_| panic!("not a number: {s}"))
}

fn button(s: &str) -> Button {
    match s {
        "select" => Button::Select,
        "menu" => Button::Menu,
        "play" => Button::Play,
        "next" => Button::Next,
        "previous" => Button::Previous,
        _ => panic!("unknown button {s}"),
    }
}

fn run_us(sys: &mut System, us: u64) {
    let end = sys.ctx.cycles + us * sys.ctx.cycles_per_us;
    if let Err(s) = sys.run_to_cycle(end) {
        panic!("stopped: {}", s.describe());
    }
}

fn measure(sys: &mut System, out: &PathBuf, ms: u64, label: &str) {
    let start_cycles = sys.ctx.cycles;
    let start_retired = sys.retired;
    let start_frames = sys.board.i2s.frames_played;
    let end = start_cycles + ms * 1000 * sys.ctx.cycles_per_us;
    while sys.ctx.cycles < end {
        if let Err(s) = sys.step() {
            if !matches!(s, Stop::Breakpoint { .. } | Stop::Watchpoint { .. }) {
                panic!("stopped: {}", s.describe());
            }
        }
    }
    let mut text = format!("label {label}\ni2s_frames {}\n", sys.board.i2s.frames_played - start_frames);
    for core in [Core::Cpu, Core::Cop] {
        let _ = writeln!(text, "{core:?} instructions {}", sys.retired[core.idx()] - start_retired[core.idx()]);
    }
    print!("{text}");
    std::fs::write(out.join(format!("{label}.busy.txt")), &text).unwrap();
}

fn main() {
    let (mut firmware, mut disk, mut out, mut steps) = (None, None, None, Vec::new());
    let mut it = std::env::args().skip(1);
    while let Some(a) = it.next() {
        let mut val = || it.next().expect("option needs a value");
        match a.as_str() {
            "--firmware" => firmware = Some(val()),
            "--disk" => disk = Some(val()),
            "--out" => out = Some(PathBuf::from(val())),
            "--do" => steps.push(val()),
            _ => panic!("unknown option {a}"),
        }
    }
    let out = out.expect("--out");
    std::fs::create_dir_all(&out).unwrap();
    let firmware = std::fs::read(firmware.expect("--firmware")).unwrap();
    let disk = std::fs::read(disk.expect("--disk")).unwrap();
    let mut sys = System::new(&Config::for_model(Model::Color4g), &firmware, disk).unwrap();
    sys.ctx.quiet = true;
    for s in &steps {
        let parts: Vec<&str> = s.split(':').collect();
        match parts[0] {
            "wait" => run_us(&mut sys, num(parts[1]) * 1000),
            "press" => {
                sys.board.set_button(button(parts[1]), true);
                run_us(&mut sys, 100_000);
                sys.board.set_button(button(parts[1]), false);
                run_us(&mut sys, 900_000);
            }
            "turn" => {
                let n: i32 = parts[1].parse().unwrap();
                for _ in 0..n.abs() {
                    sys.board.turn_wheel(n.signum());
                    run_us(&mut sys, 10_000);
                }
                run_us(&mut sys, 500_000);
            }
            "measure" => measure(&mut sys, &out, num(parts[1]), parts[2]),
            _ => panic!("unknown step {s}"),
        }
    }
}
