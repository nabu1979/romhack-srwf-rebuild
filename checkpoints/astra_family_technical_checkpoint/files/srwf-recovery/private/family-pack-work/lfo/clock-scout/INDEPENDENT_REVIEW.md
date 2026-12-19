# Independent final scout review

2026-10-30 01:12 UTC. **CODE-LEVEL GO for the isolated clock-only actual trial.**
No remaining concrete code defect found. This is not runtime timing, audio or
production acceptance. Full design/rationale and superseding decisions:
`../INDEPENDENT_CLOCK_SCOUT_REVIEW.md`.

Reviewed current source `scout_codegen.py` SHA256:
`4d06e8baaf49ffbaa34a0086ba85613bf14124b9843b69682bf44f4417b03d5c`.
Generated scout SHA256:
`e358e891c766f218a1acc8721e3b7da88e25af1d243e28437fcc300896b88c9d`.
Composed resident SHA256:
`09e4a27682724e47b7080ab6204904710b3876e72d88cf494ae10dd79c36a29b`.

## Independent findings and checks

The legacy `../irq_fixture.py` teardown incorrectly reset/acknowledged timer2
before checking foreign callback identity. The new candidate does not inherit
that defect: lost owner/configuration becomes RAM-only terminal, while own
quiescence halts0x201/acks only6. Masked/IRQ stop makes no native/BIOS calls and
may leave its inert callback until eligible main-context cleanup or cold boot.
Cleanup remains possible after invalidation; pointer absence is not claimed
before cleanup is observed.

Independently verified pinned timer source SHA
`f6f15327b36879b8d5e6a6bc721db0f6e6443a192f0a92c9f406b972e0d2778e`:
MODE0x201 halts timer2, preserves reached flags through the synchronized MODE
write; reading those retained flags catches endpoint-to-halt overflow. Any
observed overflow rejects rather than unwraps. Initial acquired arm alone may
discard old flags. MODE0x210 is one-shot/no-target-reset; rearm is intentionally
service-relative, not a continuous source-phase clock.

Independently executed against the current generated code/native registrar:

- All1024 foreign11-bit pending/mask combinations excluding bit6: acquire and
  stop preserve every foreign pending/I_MASK/software-mask bit, remove only own
  callback, and complete successfully.
- Nominal target callback rearms0x210.
- Replaced callback causes RAM-only invalidation with zero new timer writes.
- Injected65536ticks at rearm preparation, after the prior endpoint, yields
  overflow fault5/halt0x201/deferred cleanup.
- A later inert callback adds no hardware writes.

These are synthetic VM executions, not measurements. See the finite aggregate
`independent-review-report.json`; no RAM dump or original payload is included.

The1024-case matrix is reproducible from this directory with the following
review-only snippet (no emulator or media interaction):

```python
from scout_fixture import ScoutFixture, SOFTMASK, CALLBACK
n = 0
for foreign in range(2048):
    if foreign & 64:
        continue
    q = ScoutFixture()
    q.istat = foreign
    q.imask = foreign
    q.put(SOFTMASK, foreign, 2)
    assert q.acquire()
    assert q.istat == foreign
    assert q.imask == q.get(SOFTMASK, 2) == foreign | 64
    q.istat |= 64
    q.stop()
    assert q.istat == q.imask == q.get(SOFTMASK, 2) == foreign
    assert q.get(CALLBACK) == 0
    n += 1
assert n == 1024
```

## Reviewed implementation evidence

`test-report.json`:23 passing groups /163 fixtures, current generated hash.
The transient expanded-test20 failure was corrected by attributing its explicit
foreign mutation to the fixture via base VM.put; the executed scout's write
allowlist was NOT relaxed. `composition-report.json`:19 exact dry-loader cases,
387072-byte resident,39 hooks,3172-byte wrapper, unchanged bound prefix, no
modeled load hazards, and no direct main-image targets into guard second words.
Native/BIOS timing, indirect/overlay writers and actual boot remain outside
these model results. Media identity/postimage evidence belongs to the separate
private packaging/runtime reports, not the authored source manifest.

## Actual trial interpretation

Proceed with the reviewed bounded cold-boot scout and observe only authored RAM
aggregates on screen. No SPU writes, pitch leaf or native shadow mutation.
Overflow/owner/configuration/early-count faults end the trial; retain terminal
proof and cold-boot the unchanged baseline afterward. Scout entry includes
veneer/identity-check overhead; duration/post fields are interior spans, not
complete callback WCET. High delay can reject this candidate/route; it does not
prove every optimized design impossible. Low delay does not accept future
pitch-store/live/tail latency, absolute cadence or musical quality.
