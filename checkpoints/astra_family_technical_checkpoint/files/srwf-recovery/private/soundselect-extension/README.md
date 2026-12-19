# Conditional low-cost SoundSelect extension — local plan

Status: source planner and five Python structural tests passed; NOT integrated, MIPS-compiled, GUI-tested, or published. Apply after current music work as requested. Original files remain read-only.

## Change

Relocate the original 53-entry two-byte SoundSelect list into resident-owned memory and append seven entries. Original entries, their order, and original text labels remain unchanged. The existing list starts at No1 and will end at No60; its existing byte cursor, increment/decrement handler, ff terminator, and numeric renderer need no redesign.

| Added displayed No | Original logical cue | PS archive index | Neutral label |
|---:|---:|---:|---|
|54|37|33|033|
|55|48|44|044|
|56|66|55|055|
|57|67|56|056|
|58|68|57|057|
|59|61|67|067|
|60|78|68|068|

These labels denote PS archive indices, not track titles. Digits 0x30–0x39 match the native numeric conversion path at 0x80071468 in mode0; 0xff terminates game text. Their visual appearance still needs GUI confirmation.

## Integration contract

1. Call `generate_c(original_exe)` and compile the resulting private C source into the existing resident. It adds a 122-byte table, 28-byte neutral-label data and a small label hook. Do not publish generated original-table-derived assets independently.
2. Locate linker symbols `srwf_soundselect_table` and `srwf_soundselect_label`; pass their addresses to `patch_plan`. Ensure linker-owned allocated range contains the complete table and hook, and the hook lies within the loader's authenticated code range.
3. Add returned seven `(address, original_word, new_word)` patches to the existing authenticated loader contract. Do not overwrite the adjacent original dispatcher table at 0x8012cae0.
4. Keep the original SoundSelect label lookup delay-slot instruction at 0x800e3898 unchanged. Original label IDs call the original function0x8006805c; only labels240..246 return neutral strings.
5. Verify all loader patch-count bounds and existing patches remain valid. This planner does not modify existing builds or authorization checks.

## Patch sites

- label table base: 0x800e387c / 0x800e3884 (resident table +1)
- playback table base: 0x800e3958 / 0x800e395c
- next-entry table base: 0x800e3a5c / 0x800e3a60
- label function call: 0x800e3894

All original instructions are checked against the exact executable SHA256 before generating a patch. Signed low-half address reconstruction is tested across 0x8000 carry boundaries. Existing number rendering takes cursor+1; no 53-specific counter cap was found in the inspected selection/render path. Full address scan and limitations are documented in `../soundselect-static-analysis-20261030.md`.

## Acceptance checks still required

- Compile and inspect hook ABI / delay slots under the resident's existing MIPS flags.
- Original No1/17/24/53 still show original names and route identically.
- No53→54 and No60→59 work; right on60 remains60; left on1 remains1.
- No54–60 show neutral labels and request exactly the logical cues listed above.
- Runtime mapping/voice/audio checks remain separate; exposing an original cue does not establish a converted SS correspondence or classify its musical role.
- No unsupported claim that the seven are stingers or that all tracks have already been replaced.
