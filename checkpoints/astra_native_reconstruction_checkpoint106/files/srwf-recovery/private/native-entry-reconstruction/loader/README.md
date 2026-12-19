# Saved counted-chunk/index loader: fresh verification

`loader_index.py` is a **byte-identical copy** of the restored saved
`astra-common-converter/all65-package/loader_index.py`. No new 6MiB limit or
bootstrap design was required. Its hard payload cap remains **4MiB**, resident
base `0x80200000`, with 32KiB low-RAM BIOS staging and a 4096-byte wrapper region.
It uses a counted copy loop with a per-chunk CRC table, followed by whole copied
payload CRC, rather than unrolling code for each chunk.

API:

```python
contract = loader_index.make_contract(
    original_exe, padded_resident, scalar_patches,
    init_entry=linked_symbols['srwf_psf_init'],
    code_ranges=[(text_start, text_end)],
    zero_ranges=[(bss_start, bss_end)],
    index_source=linked_symbols['repacked_bgm_index'],
    index_archive_size=len(repacked_bgm),
    archive_policy='repacked-stop',
)
generated = loader_index.generate(contract)
# generated['exe'] is SRWFMOD.EXE; generated['rows']/['labels'] are test metadata.
```

The authenticated resident must contain the **complete 640-byte** new BGM index
at `index_source`, outside code/BSS. The builder must also prove that this index
is exactly the one used by the new BGM archive. All scalar preimages are checked;
the loader itself adds the guarded SetMem8 delay-slot patch, so do not include
that scalar patch twice. Do not separately scalar-patch the index span.

For an unchanged native archive, omit all three index arguments. In this mode
helper/probe/init failure returns to original executable with SetMem2. For a
repacked archive, the original index cannot safely consume shifted payloads:
`repacked-stop` deliberately fails to a diagnostic stop, without publishing
partial hooks/index or handing off. This is not an audio/native-content fallback.
Do not choose the policy implicitly or claim the repacked path returns to a
working original game. The source records that stop policy as previously
user-approved; current build scope still needs to match the parent task.

Run the fresh independent test with:

```sh
python srwf-recovery/private/native-entry-reconstruction/loader/test_loader.py
```

The test uses the exact original EXE hash for contract construction, but emits
no media. It exercises instruction-level publication, IRQ/register restoration,
load/branch delays, per-chunk/full-image corruption and read failures, alias
probe failure, original/index preimage changes, and init-induced index/scalar/
source mutations. The 64/66KiB scenarios execute every copy-loop instruction;
larger size stress cases mark their copy loop as accelerated while executing
counted-loop control and checking full byte identity. BIOS/read/init/CRC calls
are explicit stubs in the fault matrix; separate small cases execute the actual
emitted CRC instructions. None of this proves BIOS, DuckStation, physical RAM,
boot time, audio or hardware interrupt behavior.

Original source, inputs, frozen reconstruction stage and accepted baselines are
unchanged. All work is local. No RAM export, media upload or external save.
