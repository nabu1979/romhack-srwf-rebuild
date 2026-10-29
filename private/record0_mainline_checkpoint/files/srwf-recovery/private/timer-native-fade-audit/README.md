# Bounded native fade / master synchronization audit

Original and frozen source remain unchanged. This audits only the candidate's
known bit0x20 demo volume ramp, not general native command acceptance.

## Original-machine progression

`test_native_fade.py` executes original800FABE8→80100868, getter80100DEC and
bank selector80101628 on synthetic context, bank and four voice records. It does
not stub the ramp or master writer. The arithmetic oracle computes signed
truncation-toward-zero cumulative delta, applies differences to each current
master, and clamps0..127. Four cases cover127→0 in127 ticks, fractional-50/127,
low-end saturation and positive ramp;272 calls total including two post-duration
calls per case. All master series match. Completion preserves0x20 because the
original helper clears0x10; this audit does not silently clear20.

Native writer selects unreserved voices whose owner+VAB match; it does NOT prove
lease ownership or check only the custom adapter's active token list. Tests
confirm mismatched owner, mismatched VAB and reserved voices remain byte-identical;
matching voice shadow left/right only change, dirty is OR3, and no KON/KOF or SPU
MMIO writes occur. No parser/native KeyOn is called by the executed helper path.
This is original native behavior, not a broader foreign-voice preservation proof.

## Held and future source notes

`test_master_sync.c` links the actual fixed lpr/slp/sln/lease/shadow code and
candidate-local `srwf_native_voice_fade.c`. Only native allocation/critical is a
synthetic fixture. With context bit20 set, master64/32 then0/0 is applied to
already held notes and newly created notes. Both match actual slp_values, keep
pitch/ADSR, and leave an unrelated shadow unchanged. Strict GCC and ASan/UBSan
pass. This is complementary to codegen's actual-linked bridge order test; it is
not a single whole-emulator audio test.

## Entry source review

The candidate wrapper checks active owner, exact native context pointer, VAB,
and forbids all flags except20. It calls the original ramp at most once per
native60Hz callback, before synchronizing context5C/5E via lpr_master, then runs
the existing layer clock. Invalid master/error unbinds. Startup still requires
zero command flags; no blanket guard removal or high-frequency IRQ is added.
Codegen owns linkage/GP/preimages/loader/media gates and the parent owns GUI.
No timbre/envelope/gate tradeoff is authorized by these arithmetic tests.
