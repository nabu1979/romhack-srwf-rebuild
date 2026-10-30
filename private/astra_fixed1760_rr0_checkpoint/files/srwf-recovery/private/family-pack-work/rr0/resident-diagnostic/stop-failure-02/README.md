# SoundTest fade / native SE handoff diagnosis

All writes are confined to this new diagnostic directory. Media01, media02,
the98426cc corrected build, all runtime sources, and prior39 regression reports
are unchanged. No GUI, media emission, install, repository action, upload, or
RAM serialization is performed.

## Useful causal result

`owner33-report.json` reproduces the later runtime failure on actual linked984
instructions and the **original SE frontend**:

1. Ordinary record9 source callbacks naturally gate note4/physicalvoice3. Its
   original KOFF is consumed; the positive release ENVX observation retains the
   old bank1 hazard.
2. Serial native SE frontend calls at0x800FF10C (internal KeyOn JAL0x800FF1E0)
   pass owner33 / VAB0. Native SE off is0x800FF1F8. Each episode runs ordinary
   Flush/tail and actual SE off, then another ordinary callback. No physical
   voice, epoch, allocator record, or allocator choice is forced.
3. Episode17's actual allocator chooses physicalvoice3 (mask8), replacing the
   captured bank1 post-Stop record with native owner33/VAB0 state. Before Flush,
   software KON8 is queued but hardware pending KON is still0: reassignment is
   **not** already a hardware consumption witness.
4. Next ordinary callback rejects the stale release certificate, increments RRA
   errors, and latches RRD fault. Four later callbacks reach the next source
   onset (ID10), whose native allocation succeeds but strict commit rejects the
   prior RRD fault. Result: strict reason2, source steps375, bound0/runtimefault1;
   nativefault0, unresolved0, dropped0, unknown_force0. SequenceClose, deferred
   VabClose and stop_requested remain0.

This establishes a legal native SE cross-bank physical reuse failure, not a
native explicit Stop/Close failure. It does **not** authorize clearing old-bank
hazards on metadata reassignment. A future handoff must prove the replacement
hardware consumption and any required new-sample/repeat-address conditions.

## Original SoundTest command path

`native-ingress.json` executes the original command enqueue0x80054258, MAIN
dispatcher0x80054308 and type5 handler0x80054D24. With controlled command
0x0501007F, it sets state0x83, delay127, context flag0x20 and ramp amount-127.
Three original native ramps at0x800FABE8 yield124/124 and delay124, without native
owner Stop, SeqClose or voice-record byte mutations. Continued source progression
during this fade is expected. The original GUI command word itself was not read.

## Negative controls / limitations

- `report.json`: fresh short fixture has unused slots; a foreign native owner4
  allocation chooses unusedvoice4, not heldvoice3, and causes no fault. The
  supplied zero-amount type5 command is a no-op ramp control, not a fade proof.
- `reuse-report.json`: legal owner4 foreign control can select an **unconsumed**
  release hold. That path remains held but does not immediately error; it is not
  relabeled as an owner33 or consumed-hold reproduction.
- `owner33.py` may run from a retained initialized in-memory branch or perform
  its own real linked boot. It never saves or restores RAM files.
- Native contexts/VAB lookup geometry, release ENVX observations, and timer ticks
  are synthetic. These are instruction-path and causality tests, not exact GUI
  event equivalence, ADPCM audio, complete ADSR, DMA, DuckStation timing or WCET
  acceptance. No fix or new media is produced here.
