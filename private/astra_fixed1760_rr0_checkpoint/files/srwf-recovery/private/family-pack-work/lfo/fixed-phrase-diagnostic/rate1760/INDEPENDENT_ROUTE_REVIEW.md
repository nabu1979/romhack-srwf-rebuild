# Rate1760 route-only review

2026-10-30 03:14 UTC. **GO for this exact in-memory route/metadata/score/VAB-size
proposal only.** Not waveform, media, GUI, timing, allocation or quality acceptance.

- route1760.py SHA256:
  `acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238`.
- test_rate1760.py SHA256:
  `6cfac170fe835b71b8107b53b27898673359eab8a9460cd3f306297a30771bcd`.
- Four groups passed independently normally (0.413s) and under Python -O
  (0.418s): exact budget, narrow wire rewrite, fixed metadata/VAB geometry and
  actual existing C decoder/SLM guard/phase/gain checks.

Independent rational arithmetic confirms resample55/128, output rate
18,949.21875 Hz, Nyquist9,474.609375 Hz, fixed SPU pitch1760 and metadata110/181.
Full source extents261034/165474/173460 become112164/71103/74534 stored frames.
Block rounding plus one zero terminal block each gives64112/40656/42608 bytes;
phrases147376 plus retained old95088 = **242464 bytes**. Margins are1360 below
PS archive14's243824 and4224 below actual No17/archive17's246688. The alias
half_rate_frames is compatibility naming only; actual rate is55/128, not1/2.

All original routing/exclusive-channel proofs are inherited through authenticated
base.load; only constant pitch and explicit representation metadata/rate/length
fields change. Current source metadata128/181 is not accidentally retained:
new records110/181 produce exactly1760 for neutral step11584. Original program,
key/gain/ADSR, zero-depth frequency31 oscillator advancement and old sample body
remain. Corrected local target decoder/filter/Gaussian evidence is still required.

Independent literal pinned ADSR computation confirms ADSR2=0x5FEC, release rate48,
step-8, counter increment16384: from32767/reset counter it reaches zero after
**22264 output ticks (0.50485s)**. This is not hardware or reverb/tail retirement.
The existing65474-frame source-tail extent exceeds that scalar by43210 frames
(~0.97982s); treating this as actual KOFF tolerance requires no later ADSR/rate
edits, correct score/SPU clock relation and proper waveform/sample-end alignment.
Those conditions are not established by this arithmetic or logical route test.

For capacity only, appending1470 additional raw frames per phrase would yield a
243552-byte bank (272 below PS14). The exact uniform additional extent possible
under PS14 is1836 output frames/phrase (~41.63ms); under No17 it is5740
(~130.16ms). These are available bytes, **not an adopted or observed KOFF bound**.
No default shortening of source tails, new cache policy or silent quality
acceptance follows from the successful route proposal.
