#!/usr/bin/env python3
"""Build the Route A PoC-A resident (F Final) into a private directory.

Inputs are private: one or two .ras payloads plus the native
F_BGM.BIN archive (only SEQ size+FNV-1a per target entry are baked
into the generated config; no original bytes enter the resident).
Payloads are incbin'ed into a .rapayload section after BSS, so the
loader's FCORE.BIN image carries code+payload within its 4MiB
contract (80200000..80600000).  Swapping a payload = rerun this
script with the new .ras, then build_route_a_boot.py and
assemble_route_a_media.py.
"""
import argparse, hashlib, json, os, struct, subprocess
from pathlib import Path

# Same MIPS-I freestanding flags as the restored build_mips.py FLAGS
# (private reconstruction-v5), with the clock-component cpu spelling.
FLAGS = ("-target mipsel-freestanding -mcpu=mips1+noabicalls -msoft-float "
         "-std=c11 -ffreestanding -fno-builtin -fno-stack-protector -Os "
         "-G0 -mno-abicalls -fno-pic -fno-unwind-tables "
         "-fno-asynchronous-unwind-tables -mno-check-zero-division "
         "-Wall -Wextra -Werror -mllvm -disable-mips-delay-filler").split()
RAS_HEADER = struct.Struct("<4sIIIIIIII28x")
RAS2_HEADER = struct.Struct("<4sIIIIIIIIII20x")


def fnv1a(data):
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xffffffff
    return h


def archive_seq(archive, index):
    bounds = [i * 4 + struct.unpack_from("<I", archive, i * 4)[0]
              for i in range(80)]
    if bounds[0] != 320 or bounds[-1] != len(archive):
        raise ValueError("archive boundary geometry")
    entry = archive[bounds[index]:bounds[index + 1]]
    word0 = struct.unpack_from("<I", entry, 0)[0]
    seq = entry[8:word0]
    if len(seq) != word0 - 8 or not seq.startswith(b"pQES"):
        raise ValueError(f"archive entry {index} SEQ geometry")
    return seq


def parse_ras2(blob, name):
    if len(blob) < 2048 or len(blob) % 2048:
        raise ValueError(f"{name}: RAS2 must be sector aligned")
    magic, rate, pitch, intro_b, loop_b, total_b, intro_e, loop_e, ch, \
        slot_b, file_sectors = RAS2_HEADER.unpack_from(blob)
    slots = -(-total_b // slot_b) if slot_b else 0
    if magic != b"RAS2" or ch != total_b * 16 or \
            file_sectors * 2048 != len(blob) or \
            file_sectors != 1 + slots * (2 * slot_b * 16 // 2048) or \
            total_b <= intro_b or not 0 < pitch <= 0x3fff:
        raise ValueError(f"{name}: bad RAS2 header")
    return dict(rate=rate, pitch=pitch, intro_blocks=intro_b,
                loop_blocks=loop_b, total_blocks=total_b,
                intro_end=intro_e, loop_end=loop_e, channel_bytes=ch,
                slot_blocks=slot_b, slots=slots,
                file_sectors=file_sectors,
                cache_bytes=slots * 2 * slot_b * 16,
                seconds=total_b * 28 / rate)


def parse_ras(blob, name):
    if len(blob) < 64:
        raise ValueError(f"{name}: short .ras")
    magic, rate, pitch, intro_b, loop_b, total_b, intro_e, loop_e, ch = \
        RAS_HEADER.unpack_from(blob)
    if magic != b"RAS1" or ch != total_b * 16 or \
            len(blob) != 64 + 2 * ch or total_b <= intro_b or \
            not 0 < pitch <= 0x3fff:
        raise ValueError(f"{name}: bad RAS1 header")
    return dict(rate=rate, pitch=pitch, intro_blocks=intro_b,
                loop_blocks=loop_b, total_blocks=total_b,
                intro_end=intro_e, loop_end=loop_e, channel_bytes=ch,
                seconds=total_b * 28 / rate)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zig", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--archive", type=Path, required=True,
                   help="private native F_BGM.BIN")
    p.add_argument("--track", action="append", default=[],
                   metavar="ARCHIVE_INDEX:PAYLOAD.ras",
                   help="repeatable RAS1 payload track")
    p.add_argument("--stream-track", action="append", default=[],
                   metavar="ARCHIVE_INDEX:FILE.ras2:LBA",
                   help="repeatable RAS2 disc-stream track; LBA is "
                        "where assemble_route_a_media.py will place "
                        "the file (verified against its report)")
    p.add_argument("--voices", default="22,23")
    p.add_argument("--use-dma", action="store_true",
                   help="SPU DMA refill (unverified; default CPU write)")
    p.add_argument("--native-default", action="store_true",
                   help="boot with the source toggle OFF (original "
                        "sound); default is SS on")
    p.add_argument("--ring-blocks", type=int, default=2048)
    p.add_argument("--slot-blocks", type=int, default=512)
    p.add_argument("--head-slots", type=int, default=12,
                   help="slot pairs resident before playback starts")
    p.add_argument("--chunk-slots", type=int, default=2,
                   help="slot pairs per CD queue request")
    a = p.parse_args()
    if a.out.exists() or "private" not in a.out.parts:
        raise ValueError("fresh private output required")
    voices = [int(x) for x in a.voices.split(",")]
    if len(voices) != 2 or not all(0 <= v < 24 for v in voices) \
            or voices[0] == voices[1]:
        raise ValueError("voices")
    if a.ring_blocks % a.slot_blocks or a.slot_blocks > 1024:
        raise ValueError("ring/slot geometry")
    archive = a.archive.read_bytes()
    if hashlib.sha256(archive).hexdigest() != \
            "e052a1a0b93233246f36c387af52ea8d7820942123337ec1f4fcceeb6126361f":
        raise ValueError("F_BGM.BIN identity")
    repo = Path(__file__).resolve().parents[1]
    src = repo / "driver/route_a"
    a.out.mkdir(parents=True)
    if not a.track and not a.stream_track:
        raise ValueError("at least one track required")
    tracks, payload = [], bytearray()
    for spec in a.track:
        index_s, _, path_s = spec.partition(":")
        index, blob = int(index_s), Path(path_s).read_bytes()
        seq = archive_seq(archive, index)
        meta = parse_ras(blob, path_s)
        tracks.append(dict(kind=0, archive_index=index, seq_size=len(seq),
                           seq_fnv1a=fnv1a(seq),
                           payload_offset=len(payload),
                           payload_bytes=len(blob),
                           payload_sha256=hashlib.sha256(blob).hexdigest(),
                           disc_lba=0, file_sectors=0, file_id=0,
                           disc_name="", **meta))
        payload += blob
        payload += bytes((-len(payload)) % 16)
    # ID 12 is deliberately last: in PoC-B TRIAL02 the track on
    # ID 12 / RAS00002.BIN (No.10) was silent even when selected
    # first, while ID 11 / RAS00001.BIN (No.1) played.  Static
    # checks (name injection target, directory record, RAS2
    # header, media placement) found no ID-12-specific defect,
    # so the cause is unproven; TRIAL03 routes the second track
    # through ID 23 to bypass whatever ID-12-specific path it
    # was, and adds diagnostics to distinguish the stages.
    unused_ids = [11, 23, 24, 25, 26, 27, 28, 12]
    for spec in a.stream_track:
        index_s, _, rest = spec.partition(":")
        path_s, _, lba_s = rest.rpartition(":")
        index, blob = int(index_s), Path(path_s).read_bytes()
        seq = archive_seq(archive, index)
        meta = parse_ras2(blob, path_s)
        if meta["slot_blocks"] != a.slot_blocks:
            raise ValueError(f"{path_s}: slot_blocks != resident slot")
        n_stream = sum(1 for t in tracks if t["kind"] == 1)
        if n_stream >= len(unused_ids):
            raise ValueError("no unused native file ID left")
        tracks.append(dict(kind=1, archive_index=index, seq_size=len(seq),
                           seq_fnv1a=fnv1a(seq),
                           payload_offset=0, payload_bytes=0,
                           payload_sha256=hashlib.sha256(blob).hexdigest(),
                           disc_lba=int(lba_s),
                           file_id=unused_ids[n_stream],
                           disc_name="RAS%05d.BIN" % (n_stream + 1),
                           **meta))
    # Whole-song cache in expanded RAM above code/BSS (<=64KiB,
    # asserted after link) and any payload.  8MiB RAM ends at
    # 0x80800000; the loader probe verifies distinct 2MiB banks.
    cache_base = 0x80210000 + ((len(payload) + 2047) // 2048) * 2048
    cache_bytes = 0x80800000 - cache_base
    # TRIAL06 early prefetch: head slots land in a side buffer at
    # the cache tail so prefetching during the native fade/load
    # sequence does not overwrite the playing stream's cache.
    head_bytes = a.head_slots * a.slot_blocks * 32
    head_base = 0x80800000 - head_bytes
    for t in tracks:
        if t["kind"] == 1 and t["cache_bytes"] > cache_bytes - head_bytes:
            raise ValueError("stream track exceeds cache")
    (a.out / "payload.bin").write_bytes(payload)
    cfg = ["/* Generated by build_route_a_resident.py; private. */",
           f"#define RA_TRACK_COUNT {len(tracks)}",
           f"#define RA_VOICE_L {voices[0]}",
           f"#define RA_VOICE_R {voices[1]}",
           f"#define RA_USE_DMA {1 if a.use_dma else 0}",
           f"#define RA_SS_DEFAULT {0 if a.native_default else 1}",
           f"#define RA_RING_BLOCKS {a.ring_blocks}u",
           f"#define RA_SLOT_BLOCKS {a.slot_blocks}u",
           f"#define RA_CACHE_BASE 0x{cache_base:08x}u",
           f"#define RA_CACHE_BYTES {cache_bytes}u",
           f"#define RA_HEAD_SLOTS {a.head_slots}u",
           f"#define RA_CHUNK_SLOTS {a.chunk_slots}u",
           f"#define RA_HEAD_BASE 0x{head_base:08x}u",
           f"#define RA_HEAD_BYTES {head_bytes}u",
           "static const struct ra_track_cfg ra_tracks[RA_TRACK_COUNT] = {"]
    for t in tracks:
        cfg.append("    {%d, %d, %du, 0x%08xu, %du, %du, %du, %du, "
                   "%du, %du, %d, %d}," % (
            t["archive_index"], t["kind"], t["seq_size"], t["seq_fnv1a"],
            t["payload_offset"], t["payload_bytes"], t["disc_lba"],
            t["file_sectors"], t["total_blocks"], t["intro_blocks"],
            t["pitch"], t["file_id"]))
    cfg.append("};")
    cfg.append("static const char *const ra_stream_names[RA_TRACK_COUNT] = {")
    for t in tracks:
        name = ("\\" + t["disc_name"]) if t["kind"] == 1 else ""
        cfg.append('    "%s",' % name.replace("\\", "\\\\"))
    cfg.append("};")
    (a.out / "route_a_config.h").write_text("\n".join(cfg) + "\n")
    (a.out / "payload.S").write_text(
        '.section .rapayload,"a"\n.balign 16\n'
        f'.incbin "{(a.out / "payload.bin").resolve()}"\n')
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(a.out / "cache"),
               ZIG_LOCAL_CACHE_DIR=str(a.out / "local"))
    objects = []
    for name in ("srwf_route_a.c", "route_a_spu.c", "route_a_cue.c",
                 "route_a_cd.c", "route_a_cd_hw.c",
                 "route_a_resident.c", "route_a_freestanding.c",
                 "route_a_entry.S"):
        obj = a.out / (name + ".o")
        subprocess.run([str(a.zig), "cc", *FLAGS, "-I", str(src),
                        "-I", str(a.out), "-c", str(src / name),
                        "-o", str(obj)], check=True, env=env)
        objects.append(obj)
    obj = a.out / "payload.S.o"
    subprocess.run([str(a.zig), "cc", *FLAGS, "-c", str(a.out / "payload.S"),
                    "-o", str(obj)], check=True, env=env)
    objects.append(obj)
    elf = a.out / "resident.elf"
    subprocess.run([str(a.zig), "cc", "-target", "mipsel-freestanding",
                    "-mcpu=mips1", "-msoft-float", "-nostdlib",
                    "-Wl,--no-gc-sections", "-Wl,-e,ra_init",
                    "-Wl,-T," + str(src / "route_a.ld"),
                    *map(str, objects), "-o", str(elf)],
                   check=True, env=env)
    undef = subprocess.check_output(["nm", "-u", str(elf)], text=True).strip()
    if undef:
        raise ValueError("undefined symbols: " + undef)
    symbols = {}
    for line in subprocess.check_output(["nm", str(elf)], text=True).splitlines():
        parts = line.split()
        if len(parts) == 3:
            symbols[parts[2]] = int(parts[0], 16)
    if symbols.get("__bss_end", 0) > 0x80210000:
        raise ValueError("resident code/BSS exceeds 64KiB cache floor")
    report = dict(cache_base=hex(cache_base), cache_bytes=cache_bytes,
                  head_slots=a.head_slots, chunk_slots=a.chunk_slots,
        elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),
        elf_bytes=elf.stat().st_size,
        payload_bytes=len(payload),
        payload_sha256=hashlib.sha256(payload).hexdigest(),
        tracks=tracks, voices=voices, use_dma=a.use_dma,
        ss_default=0 if a.native_default else 1,
        ring_blocks=a.ring_blocks, slot_blocks=a.slot_blocks,
        symbols={k: hex(v) for k, v in sorted(symbols.items())
                 if k.startswith(("ra_", "route_a", "__ra", "__bss"))},
        runtime_validated=False,
        limits=["Link only; runtime acceptance on emulator/hardware open.",
                "SPU DMA path unverified unless use_dma and measured."])
    (a.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["elf_sha256"], "payload", len(payload),
          "tracks", [(t["archive_index"], t["payload_bytes"]) for t in tracks])


if __name__ == "__main__":
    main()
