# Common V2.20 velocity-table decoder

## Result

The authored `velocity.py` supports the original driver's complete four-segment
bytecode table rather than matching only the Mio table. It preserves the old API:

```python
from velocity import driver_v220_velocity
level = driver_v220_velocity(raw_velocity, slopes, points, levels)
```

The implementation matched **316,192** executions of the original local driver
in the unchanged, approved Mednafen M68K CPU core, with **zero differences**:

- Every velocity 0..127 for all five distinct tables present in the 65 F records,
  using two different initial register/CCR states: 1,280 executions.
- All 256 slope-byte encodings across nine byte-domain base levels and every
  input velocity, plus 20,000 deterministic arbitrary-table cases: 314,912.
- The legacy decoder's existing table remains exactly identical for all 128
  inputs. Shape/type/range validation tests also pass.

This removes only the `velocity_curve_not_in_existing_decoder` limitation for
records 6, 9, 17, 18 and 61 (99 used regions in the frozen first/steady audit).
Record 17 has no other existing feature-gate blockers; it may join the existing
nine after the complete profile/staging pipeline is rerun. Other records retain
their envelope/LFO/sample blockers. No playable-record count is claimed here.

## Source interpretation

Pinned original driver SHA-256:
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
The interpreter is at 0x3554..0x35fa. Table address resolution immediately before
it uses the layer's velocity-table index and the tone-bank velocity-table base.
The compatibility function receives the already-resolved four opcodes, three
breakpoints and three base levels, as the existing API did.

1. `CMP.B`/`BLS` selects the first inclusive upper breakpoint. Segment zero has
   implicit input/output bases of zero. Later segments use the previous pair.
2. `SUB.B` forms the byte-domain input offset. The opcode's low three bits select
   one of eight operations, while its high nibble is the shift count.
3. `LSR.B #4` also exposes opcode bit 3 through carry. For dispatch modes 1 and 7,
   it selects a 3/2 multiplier, with 16-bit intermediate wrap before division.
   This is not equivalent to unlimited-precision multiplication or a generic
   floating-point piecewise-linear curve.
4. Modes 0/4 are constant, 2/6 add/subtract the input offset, 3/5 add/subtract the
   right-shifted offset, and 1/7 add/subtract the left-shifted/3/2-scaled offset.
5. Byte arithmetic wraps. The final original signed-branch sequence maps byte
   values 0x80..0xbf to 127 and 0xc0..0xff to zero, then masks to seven bits and
   replaces zero with one. This unusual wrap/saturation is intentionally kept.

Breakpoint order is not normalized or sorted: the original ordered comparisons
are preserved for any byte table. Velocity zero remains supported by this low
level arithmetic API; it does not change the sequencer's separate note semantics.

## Independent oracle and reproduction

`velocity_oracle.cpp` is a test-only host of the **unmodified** approved M68K core
from `ssfplay_tools` commit
`a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`. It reads the user's original driver
locally, starts execution at 0x3554, injects an input table and velocity into test
RAM/registers, and stops before 0x35fc (the following total-level computation).
The original CPU executes all dispatches, condition codes and arithmetic. No
original program bytes are copied into authored source, no source-core patch is
made, and no game/emulator/media state is modified.

`test_velocity.py` checks the driver/BGM hashes and all 139 approved source blobs,
rebuilds the CPU oracle with the already-installed C++ compiler, compares the
Python arithmetic with its outputs, and records `result.json`.

```sh
python srwf-recovery/private/astra-common-converter/velocity/test_velocity.py
```

Inputs remain private at
`srwf-recovery/private/ss-recovered/inputs/ss-f/files/`.
`m68k-oracle.o` and `velocity_oracle` are disposable local test build products,
not part of the source-only manifest. The harness is solely a diagnostic CPU
host, not a change to DuckStation or any playback emulator.

## Integration boundary

Use the new import in both common feature coverage and profile table generation;
changing only the gate would leave the old generator unable to produce tables.
Do not remove any other feature refusal. The immutable baseline tools and frozen
65-record artifacts were not modified by this task. There is no gain/TL-law,
waveform, runtime profile, media or listening-quality acceptance in this result.
