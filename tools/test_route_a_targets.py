#!/usr/bin/env python3
"""Host tests for Route A target definitions (Final / F)."""
import struct
import unittest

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
        # F stage 1: core only, within the loader's 40-patch cap
        # including the automatic SetMem patch.
        self.assertEqual(len(route_a_targets.hooks_for("f")), 36)
        with self.assertRaises(ValueError):
            route_a_targets.hooks_for("f", with_features=True)

    def test_hook_sites_unique(self):
        for name in ("final", "f"):
            sites = [h[0] for h in route_a_targets.hooks_for(name)]
            self.assertEqual(len(sites), len(set(sites)), name)

    def test_config_flag_word_shared(self):
        # Same address in both games (SYS sharing premise).
        self.assertEqual(
            route_a_targets.TARGETS["final"]["addr"]["config_flags"],
            route_a_targets.TARGETS["f"]["addr"]["config_flags"])

    def test_address_defines_cover_resident(self):
        for name in ("final", "f"):
            defines = "\n".join(route_a_targets.address_defines(name))
            for key in ("RA_ADDR_GP", "RA_ADDR_CD_HEADER",
                        "RA_ADDR_FILE_NAME_TABLE",
                        "RA_ADDR_NATIVE_PLAY", "RA_ADDR_TICK_RESUME"):
                self.assertIn(key, defines)


if __name__ == "__main__":
    unittest.main()
