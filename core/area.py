"""Builds a firmware area from Apple's Firmware-11.4.2.1 and core patches, as `rainbow-installer build` does, for the
emulator tests.

The installer has no model entry for the 4G Color yet; ticket 0186 adds it. Until then the tests build the area
here, following the installer's own rules (installer-core's build::osos and firmware-format's assemble): each write
is checked against the stock osos, a write marked "new" grows osos, osos gets its new length and byte-sum checksum,
and aupd moves to 0x534600, the draft model entry's moved_aupd_offset, once osos no longer ends before it. The
directory entries keep their id and last word. Once the installer knows the Color, the tests can call it instead.

    from area import build_area
    build_area(stock_bytes, [patch_json, ...], area_bytes) -> bytes
"""

import hashlib
import struct

# From docs/research/4g-color-firmware-layout.md's draft model entry.
STOCK_SHA256 = "98d3933b125e0fa911d79c21e28dad930c426fdccdd7f4006b398eb083395606"
MOVED_AUPD_OFFSET = 0x534600
MAX_OSOS_LEN = 0x530000
IMAGE_BASE = 0x200
ENTRY_LEN = 40
ATA = b"!ATA"


def _directory(area):
    if area[0x100:0x104] != b"]ih[":
        raise ValueError("no firmware area header")
    at = struct.unpack_from("<I", area, 0x104)[0] + 512
    entries = {}
    while area[at:at + 4] == ATA:
        words = list(struct.unpack_from("<10I", area, at))
        entries[area[at + 4:at + 8][::-1].decode()] = (at, words)
        at += ENTRY_LEN
    return entries


def _osos(stock, patches):
    (_, w) = _directory(stock)["osos"]
    stock_osos = stock[w[3] + IMAGE_BASE:w[3] + IMAGE_BASE + w[4]]
    writes = []
    for p in patches:
        if p["stock_sha256"] != STOCK_SHA256:
            raise ValueError(f"{p['name']} is for another build")
        for x in p["writes"]:
            if x["image"] != "osos":
                raise ValueError(f"{p['name']} writes to {x['image']}")
            offset, data = int(x["offset"], 16), bytes.fromhex(x["data"])
            if x.get("expect") == "new":
                if offset < len(stock_osos):
                    raise ValueError(f"{p['name']}: a new write at {offset:#x} inside the stock osos")
            elif hashlib.sha256(stock_osos[offset:offset + len(data)]).hexdigest() != x["expect_sha256"]:
                raise ValueError(f"{p['name']}: the stock osos does not hold what the write at {offset:#x} expects")
            writes.append((offset, data))
    writes.sort()
    end = 0
    for offset, data in writes:
        if offset < end:
            raise ValueError(f"writes overlap at {offset:#x}")
        end = offset + len(data)
    osos = bytearray(stock_osos)
    osos.extend(bytes(max(end, len(osos)) - len(osos)))
    for offset, data in writes:
        osos[offset:offset + len(data)] = data
    return bytes(osos)


def build_area(stock, patches, area_bytes):
    """The firmware area: Apple's binary padded to area_bytes, with the patches built into osos."""
    if hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
        raise ValueError("not Apple's Firmware-11.4.2.1")
    osos = _osos(stock, patches)
    if len(osos) > MAX_OSOS_LEN:
        raise ValueError(f"osos would be {len(osos):#x} bytes, past {MAX_OSOS_LEN:#x}")
    out = bytearray(stock.ljust(area_bytes, b"\0"))
    entries = _directory(out)
    (osos_at, o), (aupd_at, a) = entries["osos"], entries["aupd"]
    osos_end = o[3] + IMAGE_BASE + len(osos)
    aupd_offset = a[3] if osos_end <= a[3] else MOVED_AUPD_OFFSET
    if osos_end > aupd_offset:
        raise ValueError(f"osos would end at {osos_end:#x}, past {aupd_offset:#x}")
    aupd_extent = stock[a[3]:a[3] + IMAGE_BASE + a[4]]
    out[o[3]:o[3] + IMAGE_BASE + o[4]] = bytes(IMAGE_BASE + o[4])
    out[a[3]:a[3] + IMAGE_BASE + a[4]] = bytes(IMAGE_BASE + a[4])
    out[o[3]:o[3] + IMAGE_BASE] = stock[o[3]:o[3] + IMAGE_BASE]
    out[o[3] + IMAGE_BASE:osos_end] = osos
    out[aupd_offset:aupd_offset + len(aupd_extent)] = aupd_extent
    o[4], o[7] = len(osos), sum(osos) & 0xFFFFFFFF
    a[3] = aupd_offset
    struct.pack_into("<10I", out, osos_at, *o)
    struct.pack_into("<10I", out, aupd_at, *a)
    return bytes(out)
