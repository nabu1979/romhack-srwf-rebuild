#!/usr/bin/env python3
"""Host tests for Route A target definitions (Final / F)."""
import re
import struct
import unittest
from pathlib import Path

import route_a_targets
from build_route_a_resident import archive_seq


def entry(seq):
    # word0 = VH offset (8 + SEQ size), SEQ at +8.
    return struct.pack("<II", 8 + len(seq), 0) + seq


class ArchiveSeqTest(unittest.TestCase):
    def test_final_boundary_form(self):
        entries = [entry(b"pQES" + bytes([i]) * 20) for i in range(79)]
        bounds = [320]
        for e in entries:
            bounds.append(bounds[-1] + len(e))
        archive = b"".join(
            struct.pack("<I", bounds[i] - i * 4) for i in range(80))
        archive += b"".join(entries)
        self.assertEqual(archive_seq(archive, 3), b"pQES" + b"\x03" * 20)

    def test_f_paired_form(self):
        entries = [entry(b"pQES" + bytes([i]) * 20) for i in range(80)]
        ranges = []
        pos = 640
        for e in entries:
            ranges.append((pos, pos + len(e)))
            pos += len(e)
        words = []
        for i, (start, end) in enumerate(ranges):
            words.append(start - (2 * i) * 4)
            words.append(end - (2 * i + 1) * 4)
        archive = b"".join(struct.pack("<I", w) for w in words)
        archive += b"".join(entries)
        self.assertEqual(
            archive_seq(archive, 33, paired=True),
            b"pQES" + bytes([33]) * 20)
        with self.assertRaises(ValueError):
            archive_seq(archive, 33)  # wrong form must not parse


class TargetsTest(unittest.TestCase):
    def test_hook_counts(self):
        # Final: 36 core + 13 feature hooks (TRIAL69 set).
        self.assertEqual(len(route_a_targets.hooks_for("final")), 49)
        # F: 36 core + 13 feature + 7 sound-test table patches.
        self.assertEqual(len(route_a_targets.hooks_for("f")), 56)
        self.assertEqual(
            len(route_a_targets.hooks_for("f", with_features=False)),
            36)

    def test_fastmem_hooks_f_only(self):
        # F + fastmem: 56 + 4 veneer patches (jump + zeroed
        # delay slot for each of memcpy/memset).
        hooks = route_a_targets.hooks_for("f", with_fastmem=True)
        self.assertEqual(len(hooks), 60)
        addrs = [h[0] for h in hooks[-4:]]
        self.assertEqual(addrs, [0x8010EC1C, 0x8010EC20,
                                 0x8010EC2C, 0x8010EC30])
        # Final never gains fastmem hooks.
        self.assertEqual(
            len(route_a_targets.hooks_for("final",
                                          with_fastmem=True)), 49)

    def test_feature_constants_match_c_defaults(self):
        # route_a_features.c #ifndef defaults are the Final
        # values (host test); they must not drift from the table.
        src = (Path(__file__).resolve().parents[1] /
               "driver/route_a/route_a_features.c").read_text()
        defaults = dict(re.findall(
            r"#define RA_FEAT_(\w+) 0x([0-9a-f]+)u", src))
        for key, (final, _f) in \
                route_a_targets.FEATURE_CONSTANTS.items():
            self.assertIn(key, defaults)
            self.assertEqual(int(defaults[key], 16), final, key)

    def test_soundselect_hooks_f_only(self):
        kinds = [h[3] for h in route_a_targets.hooks_for("f")]
        self.assertEqual(kinds.count("hi"), 3)
        self.assertEqual(kinds.count("lo"), 3)
        final_kinds = [h[3] for h in
                       route_a_targets.hooks_for("final")]
        self.assertNotIn("hi", final_kinds)

    def test_hook_sites_unique(self):
        for name in ("final", "f"):
            sites = [h[0] for h in route_a_targets.hooks_for(name)]
            self.assertEqual(len(sites), len(set(sites)), name)

    def test_config_flag_word_shared(self):
        # Same address in both games (SYS sharing premise).
        self.assertEqual(
            route_a_targets.TARGETS["final"]["addr"]["config_flags"],
            route_a_targets.TARGETS["f"]["addr"]["config_flags"])

    def test_sys_layout_offsets(self):
        # Expand handlers: Final copies config from buffer
        # +0x2018 (flags +0x202c, marker +0x2028); F from
        # +0x208 (flags +0x21c, marker +0x218).  The boot SYS
        # path reads only the sound bit at these offsets.
        final = route_a_targets.TARGETS["final"]["addr"]
        f = route_a_targets.TARGETS["f"]["addr"]
        self.assertEqual(
            (final["sys_marker_off"], final["sys_flags_off"]),
            (0x2028, 0x202C))
        self.assertEqual(
            (f["sys_marker_off"], f["sys_flags_off"]),
            (0x0218, 0x021C))

    def test_pad_base_layout(self):
        # pad_base+4/+2 = prologue pad held/edge,
        # pad_base+20/+18 = battle pad held/edge, both games.
        # (F once derived base from the battle word, reading a
        # constant table as circle/cross held.)
        for name, idx in (("final", 0), ("f", 1)):
            base = route_a_targets.TARGETS[name]["addr"]["pad_base"]
            fc = route_a_targets.FEATURE_CONSTANTS
            self.assertEqual(base + 4, fc["PROLOGUE_PAD_HELD"][idx], name)
            self.assertEqual(base + 2, fc["PROLOGUE_PAD_EDGE"][idx], name)
            self.assertEqual(base + 20, fc["PAD_HELD"][idx], name)
            self.assertEqual(base + 18, fc["PAD_EDGE"][idx], name)

    def test_address_defines_cover_resident(self):
        for name in ("final", "f"):
            defines = "\n".join(route_a_targets.address_defines(name))
            for key in ("RA_ADDR_GP", "RA_ADDR_CD_HEADER",
                        "RA_ADDR_FILE_NAME_TABLE",
                        "RA_ADDR_NATIVE_PLAY", "RA_ADDR_TICK_RESUME"):
                self.assertIn(key, defines)


if __name__ == "__main__":
    unittest.main()
