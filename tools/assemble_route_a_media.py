#!/usr/bin/env python3
"""Assemble Route A media into a private directory.

Insertion geometry (tools/route_a_targets.py): Final inserts at
sector 223500, F at 214264 (VOICE.STR end = CDDA pregap start);
FCORE.BIN, the boot wrapper and any extras go there, NULL.DA/CDDA
shift by the inserted count, and all other data sectors are
preserved byte-for-byte.  Static checks re-read the result:
sector count, preserved regions, payload sector contents and
root directory records.
"""
import argparse, hashlib, json, mmap, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import route_a_targets
import xa_sector as xa
from psf_trial_media import records, new_record, bi, both



def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", choices=("final", "f"),
                   default="final")
    p.add_argument("--raw", type=Path, required=True,
                   help="private original raw image")
    p.add_argument("--boot", type=Path, required=True,
                   help="private boot dir from build_route_a_boot.py")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--name", default="ROUTE_A_POC_A")
    p.add_argument("--extra", action="append", default=[],
                   metavar="NAME.EXT=path",
                   help="extra root file inserted after the wrapper")
    a = p.parse_args()
    if a.out.exists() or "private" not in a.out.parts:
        raise ValueError("fresh private output")
    media = route_a_targets.TARGETS[a.target]["media"]
    RAW_SHA = media["raw_sha"]
    CUT = media["cut"]
    boot_name = media["boot_name"]
    core = (a.boot / "FCORE.BIN").read_bytes()
    wrapper = (a.boot / "SRWFMOD.EXE").read_bytes()
    build = json.loads((a.boot / "build.json").read_text())
    assert hashlib.sha256(core).hexdigest() == build["core_sha256"]
    assert hashlib.sha256(wrapper).hexdigest() == build["wrapper_sha256"]
    payloads = [(b"FCORE.BIN;1", core), (boot_name + b";1", wrapper)]
    for spec in a.extra:
        name, _, path = spec.partition("=")
        payloads.append((name.encode() + b";1", Path(path).read_bytes()))
    placed, lba = [], CUT
    for name, data in payloads:
        placed.append((name, lba, data))
        lba += (len(data) + 2047) // 2048
    n = lba - CUT

    def sector(l, data, sub=8):
        s = bytearray(2352)
        s[:12] = xa.SYNC
        s[12:15] = xa.address(l)
        s[15] = 2
        s[16:20] = s[20:24] = bytes([0, 0, sub, 0])
        s[24:2072] = data.ljust(2048, b"\0")
        return xa.regenerated(s)

    a.out.mkdir(parents=True)
    with a.raw.open("rb") as f, mmap.mmap(f.fileno(), 0,
                                          access=mmap.ACCESS_READ) as raw:
        assert hashlib.sha256(raw).hexdigest() == RAW_SHA
        assert len(raw) == media["total_sectors"] * 2352
        root = xa.validate_sector(raw[22 * 2352:23 * 2352], 22)
        rs, _ = records(root)
        changed, cnf_lba, cnf = [], None, None
        for _, r, name in rs:
            r = bytearray(r)
            if name == b"SYSTEM.CNF;1":
                cnf_lba = both(r, 2)
                cnf = bytes(xa.validate_sector(
                    raw[cnf_lba * 2352:(cnf_lba + 1) * 2352],
                    cnf_lba)[:both(r, 10)]).replace(media["cnf_from"],
                                                    boot_name)
                assert boot_name in cnf
                r[10:18] = bi(len(cnf))
            if name == b"NULL.DA;1":
                assert both(r, 2) == media["null_da"]
                r[2:10] = bi(media["null_da"] + n)
            elif name not in (b"\0", b"\1"):
                assert both(r, 2) + (both(r, 10) + 2047) // 2048 <= CUT, name
            changed.append(bytes(r))
        template = next(r for _, r, name in rs
                        if name == media["cnf_from"] + b";1")
        for name, start, data in placed:
            changed.append(new_record(template, name, start, len(data)))
        newroot = b"".join(changed)
        assert len(newroot) <= 2048, len(newroot)
        pvd = bytearray(xa.validate_sector(raw[16 * 2352:17 * 2352], 16))
        assert pvd[40:72].strip() == media["pvd_volume"]
        pvd[80:88] = bi(both(pvd, 80) + n)
        patches = {16: sector(16, pvd, 9), 22: sector(22, newroot, 0x89),
                   cnf_lba: sector(cnf_lba, cnf, 0x89)}
        path = a.out / (a.name + ".bin")
        with path.open("wb") as dest:
            for l in range(CUT):
                dest.write(patches.get(l, raw[l * 2352:(l + 1) * 2352]))
            for _name, start, data in placed:
                count = (len(data) + 2047) // 2048
                for i in range(count):
                    dest.write(sector(start + i, data[i * 2048:(i + 1) * 2048],
                                      0x89 if i == count - 1 else 8))
            dest.write(raw[CUT * 2352:])

        def msf(x):
            return f"{x // 4500:02}:{x // 75 % 60:02}:{x % 75:02}"

        (a.out / (a.name + ".cue")).write_text(
            f'FILE "{a.name}.bin" BINARY\n TRACK 01 MODE2/2352\n'
            f" INDEX 01 00:00:00\n TRACK 02 AUDIO\n"
            f" INDEX 00 {msf(CUT + n)}\n INDEX 01 {msf(CUT + n + 150)}\n")
        # Static re-read checks.
        with path.open("rb") as f2, mmap.mmap(f2.fileno(), 0,
                                              access=mmap.ACCESS_READ) as chk:
            total = len(chk) // 2352
            assert len(chk) % 2352 == 0 and total == media["total_sectors"] + n
            assert chk[(CUT + n) * 2352:] == raw[CUT * 2352:]  # CDDA tail
            for l in range(CUT):
                assert chk[l * 2352:(l + 1) * 2352] == \
                    patches.get(l, raw[l * 2352:(l + 1) * 2352])
            for _name, start, data in placed:
                for i in range((len(data) + 2047) // 2048):
                    actual = xa.validate_sector(
                        chk[(start + i) * 2352:(start + i + 1) * 2352],
                        start + i)
                    assert actual == data[i * 2048:(i + 1) * 2048].ljust(
                        2048, b"\0")
            new_rs, _ = records(xa.validate_sector(chk[22 * 2352:23 * 2352],
                                                   22))
            names = [name for _, _, name in new_rs]
            for name, start, data in placed:
                rec = next(r for _, r, nm in new_rs if nm == name)
                assert both(rec, 2) == start and both(rec, 10) == len(data)
            h = hashlib.sha256(chk).hexdigest()
    report = dict(target=a.target, media=a.name + ".bin", raw_sha256=h,
                  original_sha256=RAW_SHA, inserted_sectors=n,
                  total_sectors=media["total_sectors"] + n, cut=CUT,
                  original_data_sectors_unchanged_except=sorted(patches),
                  cdda_bytes_preserved=True, root_records=[
                      nm.decode("latin1") for nm in names],
                  placed=[dict(name=nm.decode(), lba=s, bytes=len(d))
                          for nm, s, d in placed],
                  boot_core_sha256=build["core_sha256"],
                  runtime_validated=False)
    (a.out / "build.json").write_text(json.dumps(report, indent=2) + "\n")
    print(h, "inserted", n, "total", 237150 + n)


if __name__ == "__main__":
    main()
