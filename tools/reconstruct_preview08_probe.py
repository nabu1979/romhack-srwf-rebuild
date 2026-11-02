#!/usr/bin/env python3
"""Rebuild a later-source diagnostic core for F, not Preview08.

This requires the verified restored source workspace, verified canonical
candidate and originals, and the pinned Zig toolchain. Both outputs contain
private derived material and must be fresh directories within that workspace.
The build performs no media emission or runtime/quality validation.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path


RECORDS = (6, 7, 8, 15, 17, 47, 58)
PREVIEW_PAIRS = {6: 6, 8: 8, 7: 7, 17: 17, 15: 15, 43: 47, 54: 58}
# Exact-long-phrase candidates with canonical VAB admission, including the
# seven Preview08 matches. Partial candidates remain experimental; this is
# not an adopted full-F mapping or a quality decision.
EVIDENCE_PAIRS = {
    4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 11: 11, 12: 12,
    13: 13, 14: 14, 15: 15, 17: 17, 22: 22, 25: 25,
    33: 37, 35: 39, 40: 44, 43: 47, 46: 50, 51: 55,
    53: 57, 54: 58,
}
EFFECT_PAIRS = {**EVIDENCE_PAIRS, 18: 18, 28: 32, 31: 35, 36: 40,
                37: 41, 41: 45, 45: 49, 48: 52}
OCTAVE_PAIRS = {**EFFECT_PAIRS, 20: 20, 47: 51}
SHORT_PAIRS = {**OCTAVE_PAIRS, 52: 56}
SHORT38_PAIRS = {**SHORT_PAIRS, 19: 19, 23: 23, 26: 26, 29: 33, 32: 36}
# These three have only limited phrase evidence and remain diagnostic candidates.
SHORT41_NEW = {16: 16, 21: 21, 34: 38}
SHORT41_PAIRS = {**SHORT38_PAIRS, **SHORT41_NEW}
# No.49: limited two-channel phrase evidence plus a separate audio comparison;
# SS46 uses the same explicit experimental bus4 policy as other diagnostic rows.
SHORT42_NEW = {42: 46}
SHORT42_PAIRS = {**SHORT41_PAIRS, **SHORT42_NEW}
MENU50_NEW = {0: 0, 1: 1, 2: 2, 24: 24, 27: 27, 30: 34, 38: 42, 39: 43}
MENU50_PAIRS = {**SHORT42_PAIRS, **MENU50_NEW}
MENU52_EFFECT_NEW = {49: 53, 50: 54}
MENU52_PAIRS = {**MENU50_PAIRS, **MENU52_EFFECT_NEW}
MENU53_PAIRS = {**MENU52_PAIRS, 10: 10}
# Explicit menu-slot version-pair experiment; NOT a same-title/same-composition claim.
MENU54_PAIRS = {**MENU53_PAIRS, 3: 3}
MENU55_PAIRS = {**MENU54_PAIRS, 44: 48}
MENU56_PAIRS = {**MENU55_PAIRS, 67: 61}
MENU_REPORT_HASH = 'ca75204384713345d49f10ac48c7da38501e68da85dfff679a0c92bb98ac0789'
EFFECT_RECORDS = set(EFFECT_PAIRS.values()) - set(EVIDENCE_PAIRS.values())
EFFECT_POLICIES = ("live_bus4_binary_native_eon_diagnostic_v1",
                   "live_bus4_dry_control_diagnostic_v1")
AUTHORITY = "2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab"
EFFECT_REPORT_HASH = "fe6ce1b332690acce9514716df9c45ef5fa61ce2e398160bff684fc88c645b3f"
SHORT_REPORT_HASH = "5764196cb8ee226ee70c9b7a7dba3acbddea7dceda73b566f46b8cfb3be9fa76"
SOUNDSELECT_SOURCE_HASH = "6c7ba0c91a990815eff6caefd76f2fc381339e04bc089405a67ab7efbb96014c"
SOURCE_HASHES = {
    "converter/build_converter.py": "69bcccf3509fdc0646743130f91ebdc0194ec803d93e53599183776502956ff5",
    "native-switch-04/final/build_probe.py": "5fd2bdb90ce36d55051320e39299830c9c29b120bac4ea321e63f624d6e46109",
    "main-pump-03/queue-gate/plan_hooks_gate.py": "8299063c650f58a0d8433c187503429b94bf44384f73db80da78f723b351517c",
}
FAMILY_BUILDER_HASH = "4de1b59f7d236e6ddeac538fae2d45063390c1012cc156c50d3a7405801063ac"
PHRASE_REPORT_HASH = "0ea4bbb571e022157ca67a741dfb422e32071890913111958b00a6162717d399"
REFUSED_RECORDS = {10, 18, 23, 32, 35, 40, 41, 45, 46, 49, 52, 53, 54, 62}
PROFILES = {
    "preview7": PREVIEW_PAIRS,
    "evidence22": EVIDENCE_PAIRS,
    "effect30-eon": EFFECT_PAIRS,
    "effect30-dry": EFFECT_PAIRS,
    "octave32-eon": OCTAVE_PAIRS,
    "short33-eon": SHORT_PAIRS,
    "short38-eon": SHORT38_PAIRS,
    "short41-eon": SHORT41_PAIRS,
    "short42-eon": SHORT42_PAIRS,
    "menu50-eon": MENU50_PAIRS,
    "menu52-eon": MENU52_PAIRS,
    "menu53-matrix": MENU53_PAIRS,
    "menu54-version-pair": MENU54_PAIRS,
    "menu55-startup": MENU55_PAIRS,
    "menu56-extra-cues": MENU56_PAIRS,
}


def uses_effect(profile):
    return profile not in ("preview7", "evidence22")


def effect_records(profile):
    return (set(PROFILES[profile].values()) & REFUSED_RECORDS) - matrix_records(profile) if uses_effect(profile) else set()

def matrix_records(profile):
    return {10} if profile in ("menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") else set()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replace_checked(text, old, new, count):
    if text.count(old) != count:
        raise ValueError(f"unexpected source boundary: {old!r}")
    return text.replace(old, new)


def effect_banks(report_path, candidate, profile):
    """Verify paired private diagnostic inputs without admitting them canonically."""
    data = report_path.read_bytes()
    if digest(data) != EFFECT_REPORT_HASH:
        raise ValueError("diagnostic effect report identity mismatch")
    report = json.loads(data)
    if (report["status"] != "PASS_ISOLATED_DIAGNOSTIC_BUILD_AND_PRESERVATION"
            or report["canonical_candidate_identity"] != AUTHORITY
            or report["canonical_admission_unchanged"] != {"accepted_vab": 51, "refused_vab": 14}
            or report["policies"] != list(EFFECT_POLICIES)):
        raise ValueError("unexpected diagnostic effect report")
    rows = {row["record"]: row for row in report["records"]}
    variant = 1 if profile == "effect30-dry" else 0
    banks = {}
    for record in sorted(effect_records(profile)):
        row = rows[record]
        if row["status"] != "EXPLICIT_DIAGNOSTIC_PAIR_NOT_ADOPTED":
            raise ValueError(f"record {record} is not an effect diagnostic pair")
        folder = report_path.parent / f"record-{record}"
        vh = [(folder / (name + ".vh")).read_bytes() for name in ("bus4-eon", "bus4-dry-control")]
        if [digest(blob) for blob in vh] != row["vh_sha256"] or len(vh[0]) != len(vh[1]):
            raise ValueError(f"effect bank identity mismatch: {record}")
        differences = [i for i, (a, b) in enumerate(zip(*vh)) if a != b]
        if (not differences or differences != row["changed_mode_offsets"]
                or any(vh[0][i] != 4 or vh[1][i] != 0 for i in differences)):
            raise ValueError(f"unexpected effect bank difference: {record}")
        vb = (candidate / "cache" / f"record-{record}" / "samples.adpcm").read_bytes()
        if digest(vb) != row["input_sha256"]["samples.adpcm"]:
            raise ValueError(f"sample identity mismatch: {record}")
        detail = json.loads((folder / (("bus4-eon" if variant == 0 else "bus4-dry-control") + ".json")).read_text())
        if (detail["policy"] != EFFECT_POLICIES[variant] or detail["vh_sha256"] != digest(vh[variant])
                or detail["vb_sha256"] != digest(vb) or detail["canonical_admission_changed"] is not False):
            raise ValueError(f"effect policy mismatch: {record}")
        banks[record] = (vh[variant], vb)
    return banks, digest(data)


def verify_menu_additions():
    path = Path(__file__).resolve().parents[1] / 'manifests/soundtest-title-correspondence-20261101.json'
    raw = path.read_bytes()
    if digest(raw) != MENU_REPORT_HASH:
        raise ValueError('menu title evidence identity mismatch')
    evidence = json.loads(raw)
    additions = {r['ps_archive']: r['ss_record'] for r in evidence['rows']
                 if r['disposition'] == 'add_candidate' and r['title_equal']}
    if additions != MENU50_NEW or set(additions.values()) & REFUSED_RECORDS:
        raise ValueError('menu additions differ from reviewed canonical admissions')
    effect_additions = {r["ps_archive"]: r["ss_record"] for r in evidence["rows"]
                        if r["disposition"] == "dsp_refused" and r["title_equal"] and r["ss_record"] in (53,54)}
    if effect_additions != MENU52_EFFECT_NEW:
        raise ValueError("menu bus4 additions differ")
    no9 = next(r for r in evidence["rows"] if r["sound_test"] == 9)
    if not (no9["title_equal"] and no9["ps_archive"] == no9["ss_record"] == 10):
        raise ValueError("No.9 menu evidence differs")
    no12 = next(r for r in evidence["rows"] if r["sound_test"] == 12)
    if no12["title_equal"] or no12["ps_archive"] != 3 or no12["ss_record"] != 3 or no12["ss_sound_test"] != 12:
        raise ValueError("No.12 version-pair evidence differs")
    return MENU_REPORT_HASH


def verify_startup_addition():
    path = Path(__file__).resolve().parents[1] / 'manifests/extra-cues-20261102.json'
    data = path.read_bytes()
    expected = '2f5efdb3e770eae64f5ae514fabab463b46389072b08f5bc8d86cad759f09b94'
    if digest(data) != expected:
        raise ValueError('startup correspondence evidence mismatch')
    row = json.loads(data)['rows'][0]
    if (row['sound_test'], row['logical_cue'], row['ps_archive'], row['ss_record']) != (55,48,44,48):
        raise ValueError('startup route differs')
    return expected


def verify_weapon_addition():
    path = Path(__file__).resolve().parents[1] / "manifests/weapon-cue-20261102.json"
    expected = "dae02137f07031be3d0c4d81cdea7f9b1bf47baf7f0451001eb0f31178f55ed6"
    if digest(path.read_bytes()) != expected:
        raise ValueError("weapon correspondence evidence mismatch")
    return expected


def main():
    global RECORDS
    if not __debug__:
        raise RuntimeError("Inherited verification uses assertions; do not use Python -O")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--generated", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--profile", choices=tuple(PROFILES), default="preview7",
                    help="22 includes unresolved partial phrase candidates")
    ap.add_argument("--phrase-report", type=Path,
                    help="regenerated, hash-verified phrase evidence; required for evidence22")
    ap.add_argument("--effect-report", type=Path, help="private paired bus4 diagnostic report")
    ap.add_argument("--short-report", type=Path, help="verified eight-note source research report")
    ap.add_argument("--soundselect-extension", action="store_true",
                    help="experimental seven original cue menu entries; not a song map")
    ap.add_argument("--stale-voice-overlay", type=Path,
                    help="private, hash-checked experimental stale-token source overlay")
    args = ap.parse_args()
    is_effect = uses_effect(args.profile)
    pairs = PROFILES[args.profile]
    effects = effect_records(args.profile)
    if args.profile in ("menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
        verify_menu_additions()
    short_hash = None
    if args.profile in ("short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
        if args.short_report is None:
            ap.error("short38-eon requires --short-report")
        short_data = args.short_report.read_bytes()
        if digest(short_data) != SHORT_REPORT_HASH:
            raise ValueError("short phrase report identity mismatch")
        short = json.loads(short_data)
        if short["status"] != "SHORT_PHRASE_RESEARCH_NOT_A_MAPPING" or short["shuffle_control"]["trials"] != 20:
            raise ValueError("unexpected short phrase analysis")
        for ps, ss in {19: 19, 23: 23, 26: 26, 29: 33, 32: 36}.items():
            candidates = short["actual"][str(ps)]
            best = candidates[0]
            controls = short["shuffle_control"]["maximum_coherent_notes_across_all_ss"][str(ps)]
            if (best["ss_index"] != ss or best["coherent_notes"] < 60 or best["ps_channels"] < 2
                    or len(controls) != 20 or best["coherent_notes"] <= 4 * max(controls)
                    or any("status" in row for row in candidates)):
                raise ValueError(f"unsupported eight-note candidate: {ps} -> {ss}")
            best_payload = best["ss_payload_sha256"]
            if any(row["coherent_notes"] * 3 >= best["coherent_notes"] and row["ss_payload_sha256"] != best_payload
                   for row in candidates[1:]):
                raise ValueError(f"competing distinct short candidate: {ps}")
        ties = short["actual"]["29"]
        if len(ties) < 2 or ties[0]["ss_index"] != 33 or ties[1]["ss_index"] != 60 or ties[0]["ss_payload_sha256"] != ties[1]["ss_payload_sha256"]:
            raise ValueError("expected SS33/SS60 same-payload ambiguity missing")
        if args.profile in ("short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
            for ps, ss in SHORT41_NEW.items():
                candidates = short["actual"][str(ps)]
                best = candidates[0]
                if (best["ss_index"] != ss or best["coherent_notes"] < 50 or best["longest_run"] < 16
                        or best["ps_time_fraction"] < 0.15 or ss in REFUSED_RECORDS
                        or short["reverse_pitch_control"][str(ps)]
                        or any("status" in row for row in candidates)
                        or any(row["coherent_notes"] * 2 >= best["coherent_notes"]
                               and row["ss_payload_sha256"] != best["ss_payload_sha256"]
                               for row in candidates[1:])):
                    raise ValueError(f"unsupported limited diagnostic candidate: {ps} -> {ss}")
        if args.profile in ("short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
            candidates = short["actual"]["42"]
            best = candidates[0]
            if (best["ss_index"] != 46 or best["coherent_notes"] < 45 or best["longest_run"] < 20
                    or best["ps_channels"] < 2 or best["ps_time_fraction"] < 0.25
                    or any(row.get("ss_index") == 46 for row in short["reverse_pitch_control"]["42"])
                    or any("status" in row for row in candidates)
                    or any(row["coherent_notes"] * 2 >= best["coherent_notes"]
                           and row["ss_payload_sha256"] != best["ss_payload_sha256"]
                           for row in candidates[1:])):
                raise ValueError("unsupported limited diagnostic candidate: 42 -> 46")
        short_hash = digest(short_data)
    RECORDS = tuple(sorted(set(pairs.values())))
    if args.profile != "preview7":
        if args.phrase_report is None:
            ap.error("--phrase-report is required for the evidence22 profile")
        evidence_bytes = args.phrase_report.read_bytes()
        if digest(evidence_bytes) != PHRASE_REPORT_HASH:
            raise ValueError("phrase report identity mismatch")
        evidence = json.loads(evidence_bytes)
        rows = {row["ps_index"]: row for row in
                evidence["analyses"]["strict_semitone"]["ps_rows"]}
        octave_rows = {row["ps_index"]: row for row in
                       evidence["analyses"]["octave_tolerant"]["ps_rows"]}
        allowed_labels = {"strong_structurally_distributed_correspondence",
                          "long_phrase_shortlist_incomplete_structure"}
        for ps, ss in pairs.items():
            if args.profile == "menu56-extra-cues" and (ps, ss) == (67, 61):
                verify_weapon_addition()
                continue
            if args.profile in ("menu55-startup", "menu56-extra-cues") and (ps, ss) == (44, 48):
                verify_startup_addition()
                continue
            if args.profile in ("menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps == ss == 3:
                continue  # Explicit same-menu-slot version pair, not melodic identity.
            if args.profile in ("menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps == ss == 10:
                continue  # Exact original menu evidence; matrix admission remains explicit.
            if args.profile in ("menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in MENU52_EFFECT_NEW:
                continue  # Menu proof plus hash-verified existing bus4 diagnostic pair.
            if args.profile in ("menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in MENU50_NEW:
                continue  # Exact original menu/title evidence verified above.
            if args.profile in ("short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in (19, 23, 26, 29, 32):
                continue  # Explicitly checked against the separate eight-note report above.
            if args.profile in ("short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in SHORT41_NEW:
                if (rows[ps]["best_indices"] != [ss] or octave_rows[ps]["best_indices"] != [ss]
                        or rows[ps]["label"] != "limited_or_conflicting_long_phrase"
                        or octave_rows[ps]["label"] != "limited_or_conflicting_long_phrase"):
                    raise ValueError(f"unexpected limited phrase candidate: {ps} -> {ss}")
                continue
            if args.profile in ("short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in SHORT42_NEW:
                if (rows[ps]["best_indices"] != [ss] or octave_rows[ps]["best_indices"] != [ss]
                        or rows[ps]["label"] != "limited_or_conflicting_long_phrase"
                        or octave_rows[ps]["label"] != "limited_or_conflicting_long_phrase"
                        or ss not in effects):
                    raise ValueError(f"unexpected bus4 diagnostic candidate: {ps} -> {ss}")
                continue
            if args.profile in ("octave32-eon", "short33-eon", "short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps in (20, 47):
                octave = octave_rows[ps]
                if (ss in REFUSED_RECORDS or rows[ps]["best_indices"] != [ss]
                        or rows[ps]["label"] != "limited_or_conflicting_long_phrase"
                        or octave["best_indices"] != [ss] or octave["label"] not in allowed_labels):
                    raise ValueError(f"unsupported octave-tolerant candidate: {ps} -> {ss}")
                continue
            if args.profile in ("short33-eon", "short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and ps == 52:
                row, octave = rows[ps], octave_rows[ps]
                candidate = row["candidates"][0]
                coverage = candidate["ps_coverage"]
                if (ss in REFUSED_RECORDS or row["best_indices"] != [ss] or octave["best_indices"] != [ss]
                        or row["label"] != "limited_or_conflicting_long_phrase"
                        or coverage["all_note_fraction"] < 0.6 or coverage["time_union_fraction"] < 0.9
                        or len(coverage["channel_coverage"]) < 3):
                    raise ValueError("unsupported short multi-channel candidate")
                continue
            if ((ss in REFUSED_RECORDS and ss not in effects) or rows[ps]["best_indices"] != [ss]
                    or rows[ps]["label"] not in allowed_labels):
                raise ValueError(f"unsupported candidate mapping: {ps} -> {ss}")
    workspace = args.workspace.resolve(strict=True)
    stale_overlay, stale_overlay_sha = None, None
    if args.stale_voice_overlay is not None:
        from build_f38_stale_overlay import OVERLAY_SHA
        stale_overlay = args.stale_voice_overlay.resolve(strict=True)
        if not stale_overlay.is_relative_to(workspace) or 'private' not in stale_overlay.parts:
            ap.error('stale-voice overlay must be inside the private workspace')
        stale_overlay_sha = digest(stale_overlay.read_bytes())
        if stale_overlay_sha != OVERLAY_SHA:
            raise ValueError('unexpected stale-voice overlay identity')
    if args.profile in ("short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
        cache = workspace / "srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache"
        for name in ("first.sfsc", "steady.sfsc", "samples.adpcm", "staged.vh", "stream-profile.json"):
            if (cache / "record-33" / name).read_bytes() != (cache / "record-60" / name).read_bytes():
                raise ValueError(f"duplicate registration mismatch: {name}")
        if (cache / "record-33/profile.c").read_text().replace("record33", "record60") != (cache / "record-60/profile.c").read_text():
            raise ValueError("duplicate registration profile mismatch")
    soundselect = None
    if args.soundselect_extension:
        extension = workspace / "srwf-recovery/private/soundselect-extension/prepare_extension.py"
        if digest(extension.read_bytes()) != SOUNDSELECT_SOURCE_HASH:
            raise ValueError("SoundSelect planner identity mismatch")
        extension_spec = importlib.util.spec_from_file_location("soundselect_extension", extension)
        soundselect = importlib.util.module_from_spec(extension_spec)
        extension_spec.loader.exec_module(soundselect)
        target = (workspace / "srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27").read_bytes()
        soundselect_c = soundselect.generate_c(target)
    effect_hash = None
    if is_effect:
        if args.effect_report is None or not args.effect_report.resolve(strict=True).is_relative_to(workspace):
            ap.error("effect-enabled profiles require a private --effect-report inside the workspace")
        _, effect_hash = effect_banks(args.effect_report.resolve(), workspace / "srwf-recovery/private/reconstruction-v5/canonical-candidate-v3", args.profile)
    generated, out = args.generated.resolve(), args.out.resolve()
    for path in (generated, out):
        if path == workspace or not path.is_relative_to(workspace) or path.exists():
            ap.error("outputs must be fresh directories inside the restored workspace")
    if generated == out or generated in out.parents or out in generated.parents:
        ap.error("outputs must be separate directories")

    family = workspace / "srwf-recovery/private/family-pack-work"
    diagnostic = family / "rr0/resident-diagnostic"
    for rel, expected in SOURCE_HASHES.items():
        if digest((diagnostic / rel).read_bytes()) != expected:
            raise ValueError(f"restored source identity mismatch: {rel}")
    if digest((family / "build_family_pack.py").read_bytes()) != FAMILY_BUILDER_HASH:
        raise ValueError("restored family builder identity mismatch")

    converter_path = diagnostic / "converter/build_converter.py"
    spec = importlib.util.spec_from_file_location("rr0_converter_reconstruction", converter_path)
    converter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(converter)
    replace_descriptors = converter.replace_descriptors
    adaptations = []

    def adapt_paths(assets, assembly, destination, cache, pair):
        # The authenticated fresh candidate's descriptor retains its generation
        # path. Translate only the four record-9 references, and only after
        # checking the old and restored files are byte-identical.
        for phase in ("first", "steady"):
            for ext in ("sfsc", "groups"):
                suffix = f"record-9/{phase}.{ext}"
                matches = re.findall(r'^\.incbin "([^"\n]+/' + re.escape(suffix) + r')"$',
                                     assembly, flags=re.MULTILINE)
                if len(matches) != 1:
                    raise ValueError(f"ambiguous descriptor input: {suffix}")
                old = Path(matches[0])
                new = cache / f"{phase}.{ext}"
                if old.read_bytes() != new.read_bytes():
                    raise ValueError(f"descriptor source mismatch: {suffix}")
                assembly = replace_checked(assembly, str(old), str(new), 1)
                adaptations.append(suffix)
        return replace_descriptors(assets, assembly, destination, cache, pair)

    converter.replace_descriptors = adapt_paths
    converted = converter.build(generated)
    if converted.get("status") != "PASS_DISTINCT_ORIGINAL_DURATION_OWNED_NATURAL_ASSETS":
        raise ValueError("converter did not report its expected status")

    builder_path = diagnostic / "native-switch-04/final/build_probe.py"
    source = builder_path.read_text(encoding="utf-8")
    old_root = "/workspace/scratch/879b949cdddc"
    if source.count(old_root) < 5:
        raise ValueError("unexpected saved workspace references")
    source = source.replace(old_root, str(workspace))
    source = replace_checked(source, "G=P/'converter/generated'", f"G=Path({str(generated)!r})", 1)
    source = replace_checked(source, "compact.RECORDS=(9,)", f"compact.RECORDS={RECORDS!r}", 1)
    source = replace_checked(source, "[9]if args.compact9 else", f"{list(RECORDS)!r}if args.compact9 else", 3)
    if stale_overlay:
        source = replace_checked(source,
                                 "elif src.name=='srwf_layer_native.c':src=N/'src'/src.name",
                                 f"elif src.name=='srwf_layer_native.c':src=Path({str(stale_overlay)!r})", 1)
    if is_effect:
        original_refusals = "refused={10,18,23,32,35,40,41,45,46,49,52,53,54,62}"
        source = replace_checked(source, original_refusals,
                                 f"refused={sorted(REFUSED_RECORDS - effects - matrix_records(args.profile))!r}", 1)
    if is_effect or soundselect or stale_overlay:
        identity_scope = (args.profile if is_effect else "") + (effect_hash or "") + (short_hash or "")
        identity_scope += stale_overlay_sha or ""
        if soundselect:
            identity_scope += SOUNDSELECT_SOURCE_HASH + digest(soundselect_c.encode())
        source = replace_checked(source, "str(args.compact9)).encode()",
                                 f"str(args.compact9)+{identity_scope!r}).encode()", 1)
    if soundselect:
        marker = "env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR="
        source = replace_checked(source, marker,
                                 "(out/'soundselect-generated.c').write_text(soundselect_c)\n"
                                 "sources.append(out/'soundselect-generated.c')\n" + marker, 1)
    old_argv = sys.argv
    try:
        sys.argv = [str(builder_path), "--out", str(out), "--compact9", "--run-id", "1",
                    "--diagnostic-launch-contract"]
        exec(compile(source, str(builder_path), "exec"),
             {"__file__": str(builder_path), "__name__": "__main__",
              "soundselect_c": soundselect_c if soundselect else None})
    finally:
        sys.argv = old_argv

    planner = diagnostic / "main-pump-03/queue-gate/plan_hooks_gate.py"
    source = planner.read_text(encoding="utf-8")
    source = replace_checked(source, old_root, str(workspace), 1)
    try:
        sys.argv = [str(planner), "--build", str(out)]
        exec(compile(source, str(planner), "exec"),
             {"__file__": str(planner), "__name__": "__main__"})
    finally:
        sys.argv = old_argv

    build = json.loads((out / "build.json").read_text())
    plan = json.loads((out / "hook-plan.json").read_text())
    if build["descriptor_records"] != list(RECORDS) or plan["scalar_count"] != 35:
        raise ValueError("unexpected records or hook count")
    if soundselect:
        symbols = build["symbols"]
        table, hook = symbols["srwf_soundselect_table"], symbols["srwf_soundselect_label"]
        core = (out / "FCORE.BIN").read_bytes()
        if (core[table - 0x80200000:table - 0x80200000 + 122] != soundselect.inspect(target)
                or not any(start <= hook < end for start, end in plan["code_ranges"])):
            raise ValueError("SoundSelect table or hook is outside the authenticated core")
        extra = soundselect.patch_plan(target, table, hook)
        existing = {row["address"] for row in plan["scalar_patches"]}
        if len(extra) != 7 or any(address in existing or address == 0x800e3898 for address, _, _ in extra):
            raise ValueError("conflicting SoundSelect hook")
        plan["scalar_patches"].extend({"address": address, "preimage": old, "replacement": new,
                                       "symbol": "soundselect_extension"}
                                      for address, old, new in extra)
        plan["scalar_count"] = 42
        plan["future_total_scalar_count"] = 43
        plan["limits"].append("SoundSelect extension is structural only, not GUI or audio tested.")
        (out / "hook-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    report = {
        "status": "LINKED_AND_HOOK_PLAN_VERIFIED_NOT_BOOTED",
        "records": list(RECORDS),
        "profile": args.profile,
        "version_pair_not_composition_match": {"ps_archive":3,"ss_record":3,"sound_test":12} if args.profile in ("menu54-version-pair", "menu55-startup", "menu56-extra-cues") else None,
        "weapon_report_sha256": verify_weapon_addition() if args.profile == "menu56-extra-cues" else None,
        "startup_report_sha256": verify_startup_addition() if args.profile in ("menu55-startup", "menu56-extra-cues") else None,
        "menu_report_sha256": verify_menu_additions() if args.profile in ("menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") else None,
        "candidate_archive_mapping": pairs,
        "phrase_report_sha256": PHRASE_REPORT_HASH if args.profile != "preview7" else None,
        "effect_report_sha256": effect_hash,
        "short_report_sha256": short_hash,
        "duplicate_registration_ambiguity": {"ps": 29, "selected_ss": 33, "equivalent_payload_ss": 60} if short_hash else None,
        "effect_policy": EFFECT_POLICIES[1 if args.profile == "effect30-dry" else 0] if is_effect else None,
        "soundselect_extension": bool(soundselect),
        "soundselect_source_sha256": SOUNDSELECT_SOURCE_HASH if soundselect else None,
        "stale_voice_overlay_sha256": stale_overlay_sha,
        "source_sha256": SOURCE_HASHES,
        "family_builder_sha256": FAMILY_BUILDER_HASH,
        "descriptor_path_adaptations": adaptations,
        "run_id": 1,
        "core_sha256": digest((out / "FCORE.BIN").read_bytes()),
        "scalar_count": plan["scalar_count"],
        "limits": ["Separate reconstruction; Preview08 core identity is not claimed.",
                   "No media, real-game, timing or audio acceptance.",
                   "Inherited compact9 and single-record plan text describes "
                   "the source scripts, not the requested record scope.",
                   "Partial phrase candidates, record 9 RR0 and record 14 fast "
                   "LFO need further evidence before acceptance.",
                   "Octave-tolerant and short multi-channel additions remain candidate mappings.",
                   "Eight-note matches and the SS33/60 distinction remain experimental.",
                   f"This profile permits {len(effects)} non-canonical diagnostic buses; "
                   "neither policy reproduces the independent Saturn DSP."],
    }
    (out / "reconstruction-seven-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
