# Fixed-F DSP2 checked certificate (private candidate)

This is a bounded checker for the exact pinned F source corpus and the fixed
`fx_03` program. It is **not** a universal SCSP/DSP prover, a physical scheduler
certificate, or canonical/audio admission. All generated data stays private.
The existing default 51 accepted / 14 refused policy is untouched.

## What is checked

- Exact BGM and sound-driver identities; exact EXB, coefficient and MPRO hashes.
  Decoded steps26..53 must have the reviewed memoryless def-use chain, exclusive
  MIXS2 read and EFREG2 write. The real gain is an exact rational and the integer
  saturation interval is rederived as [-723,723].
- Supplied transformed/pruned plans must exactly equal a fresh parse/reachability
  pass, including the source-to-runtime region mapping. No record-ID exception.
- Actual first/steady SFSC bytes are decoded and repacked using the source score,
  including total note/control order, duration, layers and groups. Target pitch
  values are bound but their existing conversion/fidelity gate is not replaced.
- Actual profile C must have the generated data-only grammar and pointer binding.
  Region routing/TL/bias/LFO rows, source velocity tables and bend ranges are
  checked. This prevents a parallel JSON row list from hiding changed live gain.
  The exact complete profile and stream/group bytes are included in the identity.
- Every affected source key, for every legal compressed bend, has EG key scale0.
  Bypass, unsupported software pitch effects, portamento, release topology and
  unreviewed additional live DSP inputs refuse.
- A fresh sparse interval sweep uses the full signed16 sample range, maximum gate
  amplitude and conservatively decaying release tails. Source CC7/CC11 state is
  carried through loops and subsequent controls can raise a retained tail's gain.
  One extra control traversal covers every last measured traversal's late tail.
- Selected source channel fields (program, pan, bend, wheel, volume, expression,
  combined) are independently checked for a repeated steady-loop fixed point.
  This is a new check, not a reinterpretation of the earlier CC-only probe.
  Gate+release+2jitter must be shorter than one loop. Together with immutable
  periodic score/control state this justifies continuation, not six traversals
  alone. Effective pan must remain fixed for each affected region/live tail.
- Matrix Q16 coefficients are derived per transformed runtime region. Minimum
  admitted TL, 0..254 ALFO and 0..127 master components have monotone gain bounds,
  unsigned32 intermediate safety and native per-voice gain headroom. Failure
  rejects, never clamps. There are no added voices, samples or SPU work bytes.

The required contract is an explicit precondition: BGM-only bus2, bank0 mixer
with original host return overrides and return2=e0, source sequence volume≤128,
no external program/mixer/tempo/volume/bank injections or missed KOFF/infinite
pause, and **every dispatched score note/controller/program/bend event and
derived KOFF** within ±4410 source samples of one globally shifted nominal
timeline **while preserving total serialized note/controller order**. Controller
timing is explicitly included: a controller nominally later than KOFF+release+
2jitter then cannot move into that release. Total order alone is insufficient.
This must not be weakened to independent note-before-CC scheduling. Pinned static
queue/FIFO and catalog evidence do not establish all physical original execution.

The clock domain here is the **original source SCSP/EG and score 44100-sample
timeline**, not target physical SPU time. The future-control cutoff is the
conditional inequality `t_C=t0+nominal_C+δC`, `t_K=t0+nominal_K+δK`, with both
errors in `[-4410,4410]` source samples. Thus a controller with nominal time
`>nominal_K+tail+8820` cannot occur within the old source release. Neither native
nominal cadence nor current IRQ scout evidence establishes this global error
contract. A diagnostic candidate can retain this explicit conditional/approximate
label; this certificate is not a new universal or target physical timing proof.

## API and integration

```python
import checked_dsp2 as dsp2
kwargs = dict(policy=dsp2.POLICY, contract=dsp2.default_contract(),
              plans=plans, profile_rows=prof['rows'], artifacts=artifacts)
# artifacts is {filename: bytes}; mandatory names:
# first.sfsc, steady.sfsc, first.groups, steady.groups, profile.c
report = dsp2.certify(raw_bgm, driver, record, **kwargs)
c_text = dsp2.emit_c(report, raw_bgm, driver, record,
                    symbol=f'record{record}_effect', **kwargs)
```

`verify_certificate(report, raw_bgm, driver, record, **kwargs)` regenerates all
checks. `emit_c` also regenerates first: a caller-supplied success flag or a
modified/rehashed JSON report cannot create the sidecar. Certificates carry the
checker/dependency hashes, source/program/mixer/contract/score/map identities and
exact runtime profile/stream/group artifact hashes. Relocated source/cache paths
do not affect identity. `contract.example.json` documents the explicit opt-in.

Runtime ABI agreed with the isolated runtime owner:

```c
struct slp2_effect_entry {
    uint32_t left_q16, right_q16;
    uint8_t active, expected_pan, minimum_tl;
};
struct slp2_effect {
    const struct slp2_effect_entry *entries;
    uint32_t count, policy;
}; /* policy=SLP2_EFFECT_LINEAR_MATRIX_V1 (=1) */
```

Inactive rows are all zero. Active wet rows require native EON off **because**
the wet path is represented by this matrix; they are not classified as dry.
The catalog/resident must bind the exact checked immutable profile/streams to
this immutable effect object and range-authenticate its lifetime/span. Profile
pointer or minimum TL alone is not aggregate-bound authentication. That runtime
association seam is owned separately; this checker does not claim it already
exists. Do not change the legacy descriptor ABI or default policy implicitly.

## CLI

From this directory (use a **new private output directory**):

```sh
python checked_dsp2.py \
  --bgm /path/to/BGM.BIN --driver /path/to/SDDRVS.TSK --record 10 \
  --cache /path/to/private/cache/record-10 \
  --policy checked_memoryless_dsp_linear_matrix_v1 \
  --contract contract.example.json --output /path/to/private/new-certificate
```

## Verification

```sh
python test_checked_dsp2.py
python -O test_checked_dsp2.py
```

24 tests pass in each mode, including source/program/coefficient/mixer/control/
order/loop/pan/profile/minTL/map/headroom tampering, actual velocity/pointer/macro
changes, modified/rehashed certificates, all five sparse-vs-dense interval bounds,
and byte-identical CLI results after moving/renaming input paths under normal
and optimized Python. Generated sidecar C also compiles with strict C99 warnings
against the isolated runtime schema and real driver headers. See `MANIFEST.json`
for current artifact identities; no game assets, PCM or source arrays belong in
a publish candidate.

Known residuals remain: continuous target gain omits source slot quantization,
DSP arithmetic floors and one-sample wet latency; existing SPU interpolation,
envelope/LFO/bus1 approximations remain. Native mixed-output headroom, 24-voice
allocation/SE coexistence, full resident integration and listening are separate
gates. Source replay's observed max384 and 82.22% PCM agreement are not this proof.
