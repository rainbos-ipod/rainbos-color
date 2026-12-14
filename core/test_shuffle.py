#!/usr/bin/env python3
"""The core's shuffle fixes on the 4G Color in rainbow-emu (tickets 0083 and 0235).

    python3 core/test_shuffle.py

Builds the core and a firmware area with it (area.py), and boots stock 1.2.1 and the core in rainbow-emu --model
color on a 40-track testlib library with audio, four albums of 8, 10, 10 and 12 tracks. Each run sets Settings >
Shuffle to Songs or Albums, goes back to the main menu and starts Shuffle Songs. As Select comes up on it, the test
attaches over GDB, stops at the album shuffle 0x44f6c to read the list it starts from (r4) and after its call at
0xf406c to read the list it built (r0), and reads each list's tracks by their item IDs. The runs:

- songs and albums, on stock and on the core, with the random state set to 0x1e3779b1 as the shuffle starts, as
  ticket 0047's runs on the 4G did: the core shuffles as stock does.
- mix, on stock and on the core: Albums with Apple's hidden flag, the settings' +0x93, set as the shuffle starts,
  which also shuffles the songs inside each album (Album Mix's mode). With that state stock's inner shuffle, Bug 3,
  loses songs and plays others twice; the core plays every song once with each album together.
- seed0, on stock and on the core: Songs with the timer read that seeds the random index, 0x5e8, made to answer
  0 from reset. Stock's generator, Bug 2, then stalls on the index one past the end, and the list it builds loses
  a song to whatever lies past the list; the core's plays every song once, shuffled.

Needs what core/test_e2e.py needs, found the same way by core/paths.py. Everything it writes goes under
build/shuffle.
"""

import json
import re
import shutil
import struct
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import EMU, REPO, STOCK, TESTLIB  # noqa: E402
from test_crash import Gdb, free_port  # noqa: E402
from test_e2e import build_area_file, run  # noqa: E402

WORK = REPO / "build/shuffle"
TRACKS = 40
# The album shuffle 0x44f0c (3.1.1's 0x4b5cc) once it has the list to shuffle in r4, the settings' shuffle start
# 0xf3fec as it loads the hidden flag from the settings in r0, and the shuffle start after the shuffle, with the list
# it built in r0. A list: the count at +0xc and the items from +0x10, each with its track's ID at +0x10.
SOURCE_AT = 0x44F6C
FLAGS_AT = 0xF405C
BUILT_AT = 0xF406C
HIDDEN_FLAG = 0x93
# The random index's state, 0x1e3779b1, and stock's seeded flag after it (0xc078c's literal 0x105b21e8 + 4).
STATE = (0x105B21EC, struct.pack("<II", 0x1E3779B1, 1))
# The seed read 0x5e8, which 0xa9158 branches to, answers 0: mov r0, #0; mov pc, lr.
SEED_ZERO = (0x100005E8, struct.pack("<II", 0xE3A00000, 0xE1A0F00E))
# Choose English, then Settings, the main menu's fourth row, then Shuffle, Settings' third, and press Select on it
# `selects` times (1 Songs, 2 Albums); back to the main menu and down one row to Shuffle Songs; press Select there,
# and GDB attaches as it comes up, before Apple acts on it, to watch the shuffle.
NAVIGATE = ("wait 10s\npress select\nwait 1s\nturn 19\nwait 300ms\npress select\nwait 1s\nturn 14\nwait 300ms\n"
            "{selects}screenshot setting.png\npress menu\nwait 500ms\nturn 9\nwait 300ms\nscreenshot main.png\n"
            "down select\nwait 100ms\nup select\nGDB\nwait 2s\nscreenshot playing.png\n")
# How long a run may take to reach the shuffle once GDB lets it go, in seconds of real time.
SHUFFLE_TIMEOUT = 600


class Probe(Gdb):
    """test_crash.py's GDB client, with breakpoints, continuing and the registers."""

    def stop_reply(self, body):
        m = re.search(rb"thread:([0-9a-f]+);", body)
        if m:
            assert self.packet(b"Hg" + m.group(1)) == b"OK"
        return body

    def wait_stop(self, timeout):
        """Continues and waits for the next stop; at the deadline it interrupts and fails."""
        self.sock.sendall(b"$c#63")
        self.sock.settimeout(timeout)
        try:
            while not re.search(rb"\$[^#]*#..", self.buf):
                data = self.sock.recv(65536)
                if not data:
                    raise AssertionError("GDB server closed the connection")
                self.buf += data
        except TimeoutError:
            self.sock.sendall(b"\x03")
            raise AssertionError(f"no breakpoint hit within {timeout} s")
        finally:
            self.sock.settimeout(None)
        m = re.search(rb"\$([^#]*)#..", self.buf)
        self.buf = self.buf[m.end():]
        self.sock.sendall(b"+")
        return self.stop_reply(m.group(1))

    def breakpoint(self, addr, on=True):
        assert self.packet(b"%s0,%x,4" % (b"Z" if on else b"z", addr)) == b"OK"

    def registers(self):
        raw = bytes.fromhex(self.packet(b"g")[:16 * 8].decode())
        return struct.unpack("<16I", raw)

    def word(self, addr):
        return struct.unpack("<I", self.read(addr, 4))[0]

    def tracks(self, array):
        """The track IDs of a play list's items, in its order."""
        n = self.word(array + 0xC)
        items = struct.unpack(f"<{n}I", self.read(array + 0x10, 4 * n))
        return [self.word(item + 0x10) for item in items]


def albums(db):
    """Each track's album, kind 3, in the database's order."""
    def u32(at):
        return struct.unpack_from("<I", db, at)[0]
    out, at = [], 0
    while (at := db.find(b"mhit", at)) >= 0:
        header, length, count = u32(at + 4), u32(at + 8), u32(at + 12)
        q = at + header
        for _ in range(count):
            if u32(q + 12) == 3:
                out.append(db[q + 40:q + 40 + u32(q + 28)].decode("utf-16-le"))
            q += u32(q + 8)
        at += length
    return out


def runs_of(seq, album):
    """The album of each run of consecutive tracks from one album, in play order."""
    out = []
    for x in seq:
        if not out or out[-1] != album(x):
            out.append(album(x))
    return out


class ShuffleInEmulator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (STOCK, EMU, TESTLIB):
            if not p.exists():
                raise unittest.SkipTest(f"{p} is missing; see test_e2e.py's docstring")
        WORK.mkdir(parents=True, exist_ok=True)
        run(sys.executable, HERE / "build.py", "--stock", STOCK, "--out", WORK / "core")
        cls.firmware = {"stock": WORK / "stock-area.bin", "core": WORK / "area.bin"}
        build_area_file(None, cls.firmware["stock"])
        build_area_file(WORK / "core/rainbos-core.json", cls.firmware["core"])
        cls.disk = WORK / "lib40.img"
        run(TESTLIB, "--tracks", TRACKS, "--audio", "--db", WORK / "iTunesDB", "--out", cls.disk)
        cls.album_names = albums((WORK / "iTunesDB").read_bytes())

        jobs = [(fw, how) for fw in ("stock", "core") for how in ("songs", "albums", "mix", "seed0")]
        with ThreadPoolExecutor(4) as pool:
            cls.lists = dict(pool.map(cls.shuffle, jobs))

    @classmethod
    def shuffle(cls, job):
        """Runs one job; returns (job, (the list the shuffle started from, the list it built))."""
        fw, how = job
        name = f"{how}-{fw}"
        out = WORK / name
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir()
        ports = [free_port(), free_port()]
        script = NAVIGATE.format(selects="press select\nwait 500ms\n" * (1 if how in ("songs", "seed0") else 2))
        script = script.replace("GDB", f"gdb {ports[1]}")
        if how == "seed0":
            script = f"gdb {ports[0]}\n" + script
        (out / "script.txt").write_text(script)
        p = subprocess.Popen([str(EMU), "--model", "color", "--firmware", str(cls.firmware[fw]), "--disk",
                              str(cls.disk), "--quiet", "--power", "battery", "--script", str(out / "script.txt"),
                              "--out", str(out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        source = built = None
        try:
            if how == "seed0":
                gdb = Probe(ports[0], p)
                gdb.write(*SEED_ZERO)
                gdb.detach()
            gdb = Probe(ports[1], p)
            if how != "seed0":
                gdb.write(*STATE)
            for at in (SOURCE_AT, BUILT_AT) + ((FLAGS_AT,) if how == "mix" else ()):
                gdb.breakpoint(at)
            deadline = time.monotonic() + SHUFFLE_TIMEOUT
            while built is None:
                gdb.wait_stop(max(1, deadline - time.monotonic()))
                r = gdb.registers()
                pc = r[15] & 0x0FFFFFFF
                if pc == FLAGS_AT:
                    gdb.write(r[0] + HIDDEN_FLAG, b"\1")
                elif pc == SOURCE_AT and source is None:
                    source = gdb.tracks(r[4])
                elif pc == BUILT_AT and source is not None:
                    built = gdb.tracks(r[0]) if r[0] else []
            for at in (SOURCE_AT, BUILT_AT) + ((FLAGS_AT,) if how == "mix" else ()):
                gdb.breakpoint(at, False)
            gdb.detach()
        except BaseException:
            p.kill()
            raise
        finally:
            log = p.communicate()[0]
            (out / "emu.log").write_text(log)
        (out / "lists.json").write_text(json.dumps({"source": source, "built": built}))
        return job, (source, built)

    def album(self, source):
        """Maps a track ID to its album. The source list holds every track once, and the IDs are the database's
        order from the lowest."""
        base = min(source)
        return lambda x: self.album_names[x - base] if 0 <= x - base < TRACKS else None

    def order(self, fw, how):
        source, built = self.lists[fw, how]
        self.assertEqual(sorted(source), list(range(min(source), min(source) + TRACKS)), (fw, how))
        return source, built

    def test_shuffle_songs_plays_as_stock_does(self):
        source, built = self.order("core", "songs")
        self.assertEqual((source, built), self.order("stock", "songs"))
        self.assertEqual(sorted(built), sorted(source))
        self.assertGreater(len(runs_of(built, self.album(source))), len(set(self.album_names)))

    def test_shuffle_albums_plays_as_stock_does_each_album_whole_and_in_order(self):
        source, built = self.order("core", "albums")
        self.assertEqual((source, built), self.order("stock", "albums"))
        album = self.album(source)
        self.assertEqual(sorted(runs_of(built, album)), sorted(set(self.album_names)))
        for a in set(self.album_names):
            self.assertEqual([x for x in built if album(x) == a], [x for x in source if album(x) == a], a)

    def test_the_hidden_album_mix_loses_songs_on_stock(self):
        source, built = self.order("stock", "mix")
        self.assertNotEqual(sorted(built), sorted(source), "stock's inner album shuffle lost no song")

    def test_the_hidden_album_mix_plays_each_album_together_with_its_songs_shuffled_and_none_lost(self):
        source, built = self.order("core", "mix")
        album = self.album(source)
        self.assertEqual(sorted(built), sorted(source), "a song repeated or missing")
        self.assertEqual(sorted(runs_of(built, album)), sorted(set(self.album_names)), "an album split")
        self.assertTrue(any([x for x in built if album(x) == a] != [x for x in source if album(x) == a]
                            for a in set(self.album_names)), "no album's songs shuffled")

    def test_a_seed_of_zero_stalls_stocks_shuffle(self):
        source, built = self.order("stock", "seed0")
        self.assertNotEqual(sorted(built), sorted(source), "stock shuffled every song once with a seed of 0")

    def test_a_seed_of_zero_still_shuffles_every_song_once(self):
        source, built = self.order("core", "seed0")
        self.assertEqual(sorted(built), sorted(source), "a song repeated or missing")
        self.assertNotEqual(built, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
