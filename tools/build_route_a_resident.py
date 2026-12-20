#!/usr/bin/env python3
"""Build the Route A resident into a private directory.

Target is F Final by default; --target f builds for the F main
game (addresses from tools/route_a_targets.py, F archive in
start/end-pair form).

Inputs are private: the native F_BGM.BIN archive (only SEQ
size+FNV-1a per target entry are baked into the generated config;
no original bytes enter the resident) plus either .ras payloads
(incbin'ed into a .rapayload section after BSS, within the
loader's 4MiB FCORE.BIN contract 80200000..80600000) or RAS2
disc-stream tracks.  Stream tracks all live in the single
RASALL.BIN container file (native CD queue file ID 11): each
--stream-track gives the track's sector offset inside the
container, and --container optionally verifies that the container
bytes at that offset are exactly the track's RAS2.  The old
one-file-per-track layout is gone: the native queue has only 8
unused file IDs, so it cannot scale past 8 tracks.
"""
import argparse, hashlib, json, os, re, struct, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import route_a_targets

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


def archive_seq(archive, index, paired=False):
    # Final: 80 boundary values (79 entries).  F: 80 start/end
    # pairs (160 values, table 640 bytes).  Inner entry form
    # (word0 = VH offset, SEQ at +8) is the same.
    table = struct.unpack_from("<I", archive, 0)[0]
    if table != (640 if paired else 320):
        raise ValueError("archive table geometry")
    bounds = [i * 4 + struct.unpack_from("<I", archive, i * 4)[0]
              for i in range(table // 4)]
    if paired:
        start, end = bounds[2 * index], bounds[2 * index + 1]
    else:
        if bounds[0] != 320 or bounds[-1] != len(archive):
            raise ValueError("archive boundary geometry")
        start, end = bounds[index], bounds[index + 1]
    entry = archive[start:end]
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
    p.add_argument("--target", choices=("final", "f"),
                   default="final")
    p.add_argument("--zig", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--archive", type=Path, required=True,
                   help="private native F_BGM.BIN")
    p.add_argument("--track", action="append", default=[],
                   metavar="ARCHIVE_INDEX:PAYLOAD.ras",
                   help="repeatable RAS1 payload track")
    p.add_argument("--stream-track", action="append", default=[],
                   metavar="ARCHIVE_INDEX:FILE.ras2:OFFSET_SECTORS",
                   help="repeatable RAS2 disc-stream track; "
                        "OFFSET_SECTORS is the sector offset of "
                        "this RAS2 inside the RASALL.BIN container")
    p.add_argument("--container", type=Path, default=None,
                   help="RASALL.BIN container file; when given, "
                        "every stream track's RAS2 is verified "
                        "byte-for-byte against the container slice "
                        "at its offset")
    p.add_argument("--voices", default="22,23")
    p.add_argument("--use-dma", action="store_true",
                   help="SPU DMA refill (unverified; default CPU write)")
    p.add_argument("--native-default", action="store_true",
                   help="accepted for compatibility; PS (original "
                        "sound) is now the boot default, matching "
                        "the options sound item")
    p.add_argument("--ss-default", action="store_true",
                   help="pre-sync initial toggle SS; the options "
                        "config bit overrides it from the first "
                        "tick/Play sync, so this only affects a "
                        "Play before the config struct exists")
    p.add_argument("--ring-blocks", type=int, default=4096)
    p.add_argument("--slot-blocks", type=int, default=512)
    p.add_argument("--head-slots", type=int, default=16,
                   help="slot pairs resident before playback starts")
    p.add_argument("--chunk-slots", type=int, default=8,
                   help="slot pairs per CD queue request")
    p.add_argument("--map-script", type=Path, default=None,
                   help="private MAP_EFF.BIN for battle-skip display")
    p.add_argument("--map-meta", type=Path, default=None,
                   help="private 782-byte cache metadata for "
                        "battle-skip display")
    p.add_argument("--fastmem", action="store_true",
                   help="F only: link route_a_fastmem.c (BIOS "
                        "memcpy/memset veneer replacements)")
    a = p.parse_args()
    if a.out.exists() or "private" not in a.out.parts:
        raise ValueError("fresh private output required")
    if a.fastmem and a.target != "f":
        raise ValueError("fastmem is F-only")
    voices = [int(x) for x in a.voices.split(",")]
    if len(voices) != 2 or not all(0 <= v < 24 for v in voices) \
            or voices[0] == voices[1]:
        raise ValueError("voices")
    if a.ring_blocks % a.slot_blocks or a.slot_blocks > 1024:
        raise ValueError("ring/slot geometry")
    target = route_a_targets.TARGETS[a.target]
    archive = a.archive.read_bytes()
    if hashlib.sha256(archive).hexdigest() != target["archive_sha"]:
        raise ValueError("BGM archive identity")
    repo = Path(__file__).resolve().parents[1]
    src = repo / "driver/route_a"
    a.out.mkdir(parents=True)
    if not a.track and not a.stream_track:
        raise ValueError("at least one track required")
    tracks, payload = [], bytearray()
    for spec in a.track:
        index_s, _, path_s = spec.partition(":")
        index, blob = int(index_s), Path(path_s).read_bytes()
        seq = archive_seq(archive, index, target["archive_paired"])
        meta = parse_ras(blob, path_s)
        tracks.append(dict(kind=0, archive_index=index, seq_size=len(seq),
                           seq_fnv1a=fnv1a(seq),
                           payload_offset=len(payload),
                           payload_bytes=len(blob),
                           payload_sha256=hashlib.sha256(blob).hexdigest(),
                           container_offset_sectors=0,
                           file_sectors=0, file_id=0,
                           ss_record=0xffff, **meta))
        payload += blob
        payload += bytes((-len(payload)) % 16)
    # Every stream track shares native file ID 11, the one ID
    # proven to play in PoC-B (TRIAL02: the track on ID 12 was
    # silent for an unproven ID-specific reason; ID 11 played).
    # Tracks are distinguished by sector offset inside the
    # container, which the native queue API takes as a byte
    # offset within the file.
    container = a.container.read_bytes() if a.container else None
    if container is not None and len(container) % 2048:
        raise ValueError("container must be sector aligned")
    for spec in a.stream_track:
        index_s, _, rest = spec.partition(":")
        path_s, _, off_s = rest.rpartition(":")
        index, blob = int(index_s), Path(path_s).read_bytes()
        offset = int(off_s)
        seq = archive_seq(archive, index, target["archive_paired"])
        meta = parse_ras2(blob, path_s)
        if meta["slot_blocks"] != a.slot_blocks:
            raise ValueError(f"{path_s}: slot_blocks != resident slot")
        if offset < 0:
            raise ValueError(f"{path_s}: negative container offset")
        if container is not None:
            start = offset * 2048
            if container[start:start + len(blob)] != blob:
                raise ValueError(
                    f"{path_s}: container slice at sector {offset} "
                    "does not match the RAS2")
        # SS record number for manager-BGM-byte prefetch,
        # carried in the RAS2 filename (archiveNN_recordMM).
        m = re.search(r"_record(\d+)", Path(path_s).name)
        tracks.append(dict(kind=1, archive_index=index, seq_size=len(seq),
                           seq_fnv1a=fnv1a(seq),
                           payload_offset=0, payload_bytes=0,
                           payload_sha256=hashlib.sha256(blob).hexdigest(),
                           container_offset_sectors=offset,
                           file_id=11,
                           ss_record=int(m.group(1)) if m else 0xffff,
                           **meta))
    # Identification must be unambiguous and container slices
    # must not overlap: a size+hash collision would play the
    # wrong track, an overlap would corrupt both.
    seen_seq, seen_archive, spans = {}, set(), []
    for t in tracks:
        key = (t["seq_size"], t["seq_fnv1a"])
        if key in seen_seq:
            raise ValueError(
                f"SEQ size+hash collision: archive "
                f"{seen_seq[key]} and {t['archive_index']}")
        seen_seq[key] = t["archive_index"]
        if t["archive_index"] in seen_archive:
            raise ValueError(f"duplicate archive {t['archive_index']}")
        seen_archive.add(t["archive_index"])
        if t["kind"] == 1:
            spans.append((t["container_offset_sectors"],
                          t["container_offset_sectors"] +
                          t["file_sectors"], t["archive_index"]))
    spans.sort()
    for (s0, e0, a0), (s1, _e1, a1) in zip(spans, spans[1:]):
        if s1 < e0:
            raise ValueError(
                f"container overlap: archive {a0} [{s0},{e0}) and "
                f"archive {a1} at {s1}")
    # Battle-skip display assets ride in the payload after any
    # RAS1 tracks.  Both are pinned by SHA-256 per target:
    # MAP_EFF.BIN from the original disc and the captured cache
    # metadata the old builds used.
    feature_assets = None
    if bool(a.map_script) != bool(a.map_meta):
        raise ValueError("--map-script and --map-meta go together")
    if a.map_script:
        if not target["map_script_sha"]:
            raise ValueError(
                "battle-skip display assets are not ported to "
                f"target {a.target} yet")
        script = a.map_script.read_bytes()
        meta = a.map_meta.read_bytes()
        if hashlib.sha256(script).hexdigest() != \
                target["map_script_sha"]:
            raise ValueError("MAP_EFF.BIN identity")
        if len(meta) != 782 or hashlib.sha256(meta).hexdigest() != \
                target["map_meta_sha"]:
            raise ValueError("map-meta identity")
        payload += bytes((-len(payload)) % 16)
        script_off = len(payload)
        payload += script
        payload += bytes((-len(payload)) % 16)
        meta_off = len(payload)
        payload += meta
        payload += bytes((-len(payload)) % 16)
        feature_assets = dict(script_offset=script_off,
                              script_bytes=len(script),
                              script_sha256=hashlib.sha256(script).hexdigest(),
                              meta_offset=meta_off, meta_bytes=len(meta),
                              meta_sha256=hashlib.sha256(meta).hexdigest())
    # Whole-song cache in expanded RAM above code/BSS and any
    # payload.  The floor rose from 0x80210000 to 0x80220000
    # when the final-features code (battle skip display state
    # and packet pools) pushed BSS past 64KiB; the longest
    # track cache still fits with margin (asserted below).
    # 8MiB RAM ends at 0x80800000; the loader probe verifies
    # distinct 2MiB banks.
    cache_base = 0x80220000 + ((len(payload) + 2047) // 2048) * 2048
    cache_bytes = 0x80800000 - cache_base
    for t in tracks:
        if t["kind"] == 1 and t["cache_bytes"] > cache_bytes:
            raise ValueError("stream track exceeds cache")
    (a.out / "payload.bin").write_bytes(payload)
    cfg = ["/* Generated by build_route_a_resident.py; private. */",
           f"#define RA_TRACK_COUNT {len(tracks)}",
           f"#define RA_VOICE_L {voices[0]}",
           f"#define RA_VOICE_R {voices[1]}",
           f"#define RA_USE_DMA {1 if a.use_dma else 0}",
           f"#define RA_SS_DEFAULT {1 if a.ss_default else 0}",
           f"#define RA_RING_BLOCKS {a.ring_blocks}u",
           f"#define RA_SLOT_BLOCKS {a.slot_blocks}u",
           f"#define RA_CACHE_BASE 0x{cache_base:08x}u",
           f"#define RA_CACHE_BYTES {cache_bytes}u",
           f"#define RA_HEAD_SLOTS {a.head_slots}u",
           f"#define RA_CHUNK_SLOTS {a.chunk_slots}u",
           "static const struct ra_track_cfg ra_tracks[RA_TRACK_COUNT] = {"]
    for t in tracks:
        cfg.append("    {%d, %d, %du, 0x%08xu, %du, %du, %du, %du, "
                   "%du, %du, %d, %d, %d}," % (
            t["archive_index"], t["kind"], t["seq_size"], t["seq_fnv1a"],
            t["payload_offset"], t["payload_bytes"],
            t["container_offset_sectors"],
            t["file_sectors"], t["total_blocks"], t["intro_blocks"],
            t["pitch"], t["file_id"], t["ss_record"]))
    cfg.append("};")
    fcfg = ["/* Generated by build_route_a_resident.py; private. */"]
    fcfg += route_a_targets.feature_defines(a.target)
    if a.target == "f":
        fcfg.append("#define RA_SOUNDSELECT57 1")
        cfg.append("#define RA_SOUNDSELECT57 1")
    if feature_assets:
        fcfg.append(f"#define RA_MAP_SCRIPT_OFFSET "
                    f"{feature_assets['script_offset']}u")
        fcfg.append(f"#define RA_MAP_META_OFFSET "
                    f"{feature_assets['meta_offset']}u")
    (a.out / "route_a_features_config.h").write_text(
        "\n".join(fcfg) + "\n")
    cfg.append("#define RA_CONTAINER_FILE_ID 11u")
    cfg.append('#include "route_a_addresses.h"')
    (a.out / "route_a_addresses.h").write_text(
        "\n".join(route_a_targets.address_defines(a.target)) + "\n")
    cfg.append('static const char ra_container_name[] = '
               '"\\\\RASALL.BIN";')
    (a.out / "route_a_config.h").write_text("\n".join(cfg) + "\n")
    (a.out / "payload.S").write_text(
        '.section .rapayload,"a"\n.balign 16\n'
        f'.incbin "{(a.out / "payload.bin").resolve()}"\n')
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(a.out / "cache"),
               ZIG_LOCAL_CACHE_DIR=str(a.out / "local"))
    objects = []
    sources = ["srwf_route_a.c", "route_a_spu.c", "route_a_cue.c",
               "route_a_cd.c", "route_a_cd_hw.c",
               "route_a_resident.c", "route_a_features.c",
               "route_a_voice_diag.c",
               "route_a_freestanding.c",
               "route_a_entry.S"]
    if a.fastmem:
        sources.append("route_a_fastmem.c")
    for name in sources:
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
    if symbols.get("__bss_end", 0) + len(payload) > cache_base:
        raise ValueError("resident code/BSS/payload exceeds cache floor")
    report = dict(target=a.target, fastmem=a.fastmem,
                  cache_base=hex(cache_base), cache_bytes=cache_bytes,
                  head_slots=a.head_slots, chunk_slots=a.chunk_slots,
        elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),
        elf_bytes=elf.stat().st_size,
        payload_bytes=len(payload),
        payload_sha256=hashlib.sha256(payload).hexdigest(),
        tracks=tracks, voices=voices, use_dma=a.use_dma,
        container=(dict(bytes=len(container),
                        sectors=len(container) // 2048,
                        sha256=hashlib.sha256(container).hexdigest())
                   if container is not None else None),
        feature_assets=feature_assets,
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
