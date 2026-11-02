#!/usr/bin/env python3
"""Assemble a private, source-built F diagnostic BIN/CUE from verified inputs.

This emits game-derived material. It is not a final build, a verified song map,
or permission to distribute. Inputs are read only and output must be fresh.
"""
import argparse
import hashlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path

import reconstruct_preview08_probe as profiles


def digest(data):
    return hashlib.sha256(data).hexdigest()


def enable_experimental_43_hook_contract(loader):
    """Permit exactly the extension's count; retain preimage and 4096-byte checks."""
    if digest(Path(loader.__file__).read_bytes()) != "0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f":
        raise ValueError("loader source identity mismatch")
    source = inspect.getsource(loader._scalar_contract)
    old = "1<=len(out)<=40"
    if source.count(old) != 1:
        raise ValueError("unexpected loader hook-count boundary")
    source = source.replace(old, "1<=len(out)<=43")
    exec(compile(source, "<experimental-43-hook-contract>", "exec"), loader.__dict__)


def main():
    if not __debug__:
        raise RuntimeError("Inherited verification uses assertions; do not use Python -O")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, required=True)
    ap.add_argument("--build", type=Path, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--cue", type=Path, required=True)
    ap.add_argument("--effect-report", type=Path, help="private paired bus4 diagnostic report for effect30")
    ap.add_argument("--short-report", type=Path, help="verified eight-note source research report")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    workspace = args.workspace.resolve(strict=True)
    build = args.build.resolve(strict=True)
    out = args.out.resolve()
    if not build.is_relative_to(workspace):
        ap.error("--build must be inside the restored workspace")
    if out == workspace or not out.is_relative_to(workspace) or out.exists():
        ap.error("--out must be a fresh directory inside the restored workspace")

    private = workspace / "srwf-recovery/private"
    sys.path[:0] = [str(private / "native-entry-reconstruction/loader"),
                    str(private / "native-entry-reconstruction/compact31"),
                    str(private / "astra-common-converter/all65-package"),
                    str(private / "reconstruction-v5")]
    import archive
    import disc_layout_compact as disc
    import loader_index as loader
    from prepare_canonical_candidate import verify_candidate

    authority = "2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab"
    candidate = private / "reconstruction-v5/canonical-candidate-v3"
    verify_candidate(candidate, authority)
    manifest = json.loads((build / "reconstruction-seven-report.json").read_text())
    metadata = json.loads((build / "build.json").read_text())
    plan = json.loads((build / "hook-plan.json").read_text())
    if manifest["status"] != "LINKED_AND_HOOK_PLAN_VERIFIED_NOT_BOOTED":
        raise ValueError("unverified reconstruction build")
    profile = manifest["profile"]
    if profile not in profiles.PROFILES:
        raise ValueError("unknown diagnostic profile")
    if profile in ("menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues") and manifest.get("menu_report_sha256") != profiles.verify_menu_additions():
        raise ValueError("menu title evidence mismatch")
    if profile in ("menu55-startup", "menu56-extra-cues") and manifest.get("startup_report_sha256") != profiles.verify_startup_addition():
        raise ValueError("startup correspondence evidence mismatch")
    if profile == "menu56-extra-cues" and manifest.get("weapon_report_sha256") != profiles.verify_weapon_addition():
        raise ValueError("weapon correspondence evidence mismatch")
    is_effect = profiles.uses_effect(profile)
    pairs = profiles.PROFILES[profile]
    effects = profiles.effect_records(profile)
    recorded_pairs = {int(k): v for k, v in manifest["candidate_archive_mapping"].items()}
    if recorded_pairs != pairs or metadata["descriptor_records"] != sorted(set(pairs.values())):
        raise ValueError("build records or candidate mapping differ from reviewed profile")
    if profile != "preview7" and manifest["phrase_report_sha256"] != profiles.PHRASE_REPORT_HASH:
        raise ValueError("phrase-evidence identity mismatch")
    if profile in ("short38-eon", "short41-eon", "short42-eon", "menu50-eon", "menu52-eon", "menu53-matrix", "menu54-version-pair", "menu55-startup", "menu56-extra-cues"):
        if args.short_report is None or digest(args.short_report.read_bytes()) != profiles.SHORT_REPORT_HASH or manifest["short_report_sha256"] != profiles.SHORT_REPORT_HASH:
            raise ValueError("short phrase report identity mismatch")
    core = (build / "FCORE.BIN").read_bytes()
    core_hash = digest(core)
    if core_hash != metadata["resident_sha256"] or core_hash != manifest["core_sha256"] or core_hash != plan["resident_sha256"]:
        raise ValueError("resident identity mismatch")
    for rel, expected in metadata["source_sha256"].items():
        source = (workspace / rel).resolve(strict=True)
        if not source.is_relative_to(workspace) or digest(source.read_bytes()) != expected:
            raise ValueError(f"build source mismatch: {rel}")
    extension = manifest.get("soundselect_extension", False)
    scalar_count = 42 if extension else 35
    if len(plan["scalar_patches"]) != scalar_count or plan["scalar_count"] != scalar_count:
        raise ValueError("unexpected native hook count")
    if extension:
        enable_experimental_43_hook_contract(loader)

    cache = candidate / "cache"
    canonical_records = set(pairs.values()) - effects - profiles.matrix_records(profile)
    banks = {record: ((cache / f"record-{record}/staged.vh").read_bytes(),
                      (cache / f"record-{record}/samples.adpcm").read_bytes())
             for record in canonical_records}
    if is_effect:
        if args.effect_report is None or not args.effect_report.resolve(strict=True).is_relative_to(workspace):
            ap.error("effect-enabled profiles require a private --effect-report inside the workspace")
        effect_banks, effect_hash = profiles.effect_banks(args.effect_report.resolve(), candidate, profile)
        if effect_hash != manifest["effect_report_sha256"]:
            raise ValueError("effect report differs from core build")
        expected_refused = sorted(profiles.REFUSED_RECORDS - effects - profiles.matrix_records(profile))
        if metadata["vab_refused_records"] != expected_refused:
            raise ValueError("diagnostic admission differs from effect profile")
        banks.update(effect_banks)
    if profiles.matrix_records(profile):
        from rebuild_checked_dsp2 import load as load_checked, HASHES
        identity = manifest.get('checked_dsp2')
        if not identity or identity['sha256'] != HASHES or 'slp2_values_effect' not in metadata['symbols']:
            raise ValueError('checked DSP2 runtime identity missing')
        _, checked_blobs, checked_sample = load_checked(workspace/identity['path'], workspace)
        banks[10] = (checked_blobs['staged.vh'], checked_sample.read_bytes())
    original_archive = (private / "reconstruction-v5/mapping-inventory/inputs/ps-f/files/BGM.BIN").read_bytes()
    if manifest.get("asset_variant"):
        from rebuild_asset_variant import load as load_variant
        identity = manifest["asset_variant"]
        variant, files, variant_hash = load_variant(workspace / identity["path"], workspace)
        if variant_hash != identity["sha256"] or variant['record'] not in canonical_records:
            raise ValueError('core/media asset variant mismatch')
        banks[variant['record']] = (files['staged.vh'].read_bytes(), files['samples.adpcm'].read_bytes())
    target = (private / "reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27").read_bytes()
    if extension:
        extension_path = private / "soundselect-extension/prepare_extension.py"
        if digest(extension_path.read_bytes()) != profiles.SOUNDSELECT_SOURCE_HASH or manifest["soundselect_source_sha256"] != profiles.SOUNDSELECT_SOURCE_HASH:
            raise ValueError("SoundSelect source identity mismatch")
        spec = importlib.util.spec_from_file_location("soundselect_extension", extension_path)
        soundselect = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(soundselect)
        symbols = metadata["symbols"]
        table, hook = symbols["srwf_soundselect_table"], symbols["srwf_soundselect_label"]
        expected = soundselect.patch_plan(target, table, hook)
        actual = [(row["address"], row["preimage"], row["replacement"]) for row in plan["scalar_patches"][-7:]]
        if (actual != expected or core[table - 0x80200000:table - 0x80200000 + 122] != soundselect.inspect(target)
                or not any(start <= hook < end for start, end in plan["code_ranges"])):
            raise ValueError("SoundSelect plan or resident content mismatch")
    scope = f"Private {profile} source-built diagnostic; candidates are not accepted mappings"
    mapping = {"scope": scope, "entries": [{"ps_archive_entry": k, "ss_record": v}
                                          for k, v in pairs.items()]}
    packed, _ = archive.repack(original_archive, mapping=pairs, banks=banks, scope=scope, alignment=4)
    index = plan["index_source"] - 0x80200000
    if index < 0 or core[index:index + 640] != bytes(640):
        raise ValueError("resident index reservation mismatch")
    bound = core[:index] + packed[:640] + core[index + 640:]
    patches = [(r["address"], r["preimage"], r["replacement"]) for r in plan["scalar_patches"]]
    boot = {"patches": patches, "init_entry": plan["init_entry"],
            "code_ranges": plan["code_ranges"], "zero_ranges": plan["zero_ranges"],
            "index_source": plan["index_source"]}
    contract = loader.make_contract(target, bound, patches, init_entry=boot["init_entry"],
                                    code_ranges=boot["code_ranges"], zero_ranges=boot["zero_ranges"],
                                    index_source=boot["index_source"], index_archive_size=len(packed),
                                    archive_policy="repacked-stop")
    if len(contract["patches"]) != scalar_count + 1:
        raise ValueError("unexpected loader hook count")
    generated_wrapper = loader.generate(contract)
    wrapper = generated_wrapper["exe"]
    raw, cue = args.raw.read_bytes(), args.cue.read_bytes()
    changes, result = disc.plan(raw, cue, mapping_document=mapping, banks=banks,
                                core_template=core, boot_spec=boot)
    if result != disc.validate(raw, cue, changes, mapping_document=mapping, banks=banks,
                               core_template=core, boot_spec=boot):
        raise ValueError("independent media validation differs")

    out.mkdir(parents=True, exist_ok=False)
    image = out / "SRWF_F_DIAGNOSTIC.bin"
    with image.open("xb") as stream:
        for lba in range(len(raw) // 2352):
            stream.write(changes.get(lba, raw[lba * 2352:(lba + 1) * 2352]))
    with image.open("rb") as stream:
        for lba in range(len(raw) // 2352):
            if stream.read(2352) != changes.get(lba, raw[lba * 2352:(lba + 1) * 2352]):
                raise ValueError(f"readback mismatch at sector {lba}")
        if stream.read(1):
            raise ValueError("unexpected trailing image data")
    original_name = disc.cue_geometry(cue)["file"].encode("ascii")
    if cue.count(original_name) != 1:
        raise ValueError("ambiguous CUE filename")
    (out / "SRWF_F_DIAGNOSTIC.cue").write_bytes(cue.replace(original_name, image.name.encode("ascii")))
    (out / "FCORE.bound.BIN").write_bytes(bound)
    (out / "SRWFMOD.EXE").write_bytes(wrapper)
    (out / "media-preparation.json").write_text(json.dumps({"contract": contract, "scope": scope}, indent=2) + "\n")
    report = {"status": "PRIVATE_MEDIA_SECTOR_VERIFIED_NOT_BOOTED", "profile": profile,
              "effect_policy": manifest.get("effect_policy"),
              "soundselect_extension": extension,
              "wrapper_code_data_bytes": generated_wrapper["code_data_bytes"],
              "experimental_hook_limit": 43 if extension else None,
              "candidate_archive_mapping": pairs, "image_bytes": image.stat().st_size,
              "image_sha256": digest(image.read_bytes()), "archive_sha256": digest(packed),
              "bound_core_sha256": digest(bound), "wrapper_sha256": digest(wrapper),
              "limits": ["No real-game, audio, lifecycle, or fidelity acceptance.",
                         "This private image is not a final deliverable."]}
    (out / "diagnostic-media-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
