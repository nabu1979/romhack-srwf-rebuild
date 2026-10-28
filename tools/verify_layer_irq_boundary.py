"""Read-only original tick/IRQ coverage audit, no hook or clock activation."""
import hashlib
import json
import struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'

def audit(data):
 if hashlib.sha256(data).hexdigest()!=SHA:raise ValueError('original revision')
 def word(a):return struct.unpack_from('<I',data,a-0x80010000+0x800)[0]
 def need(a,w):
  if word(a)!=w:raise ValueError('preimage mismatch '+hex(a))
 def jal(a,target):need(a,0x0c000000|((target>>2)&0x3ffffff))
 def branch(a,target):
  w=word(a);imm=w&65535;imm=imm-65536 if imm&32768 else imm
  if w>>26 not in(4,5,6,7) or a+4+4*imm!=target:raise ValueError('branch target')
 jal(0x80053fa8,0x800fbc28);need(0x80053fac,0x24040001)
 need(0x800525b0,0x800fbcd0);need(0x800fbcd0,0x2402003c)
 need(0x800fbcd4,0x3c018015);need(0x800fbcdc,0xac2201f4)
 jal(0x80053fe4,0x800fa8b8);need(0x8012d544,0x800fa978)
 need(0x800fa978,0x27bdffc8)
 branch(0x800fa9ac,0x800fabb8);branch(0x800fa9d0,0x800fabb0)
 jal(0x800fa9bc,0x800fdcc8)
 need(0x800fabb0,0x3c018015);need(0x800fabb4,0xac2001ec)
 need(0x800fabe0,0x03e00008);need(0x800fabe4,0x27bd0038)
 need(0x800fa8c4,0x00002021) # SsStart2 passes a0=0
 branch(0x800fa6e4,0x800fa6fc)
 branch(0x800fa6fc,0x800fa710)
 need(0x800fa704,0x24020001);need(0x800fa70c,0xa0a20000)
 jal(0x800fa7fc,0x80102bbc)
 jal(0x800fa814,0x8010f874);jal(0x800fa824,0x8010f73c)
 need(0x800fa68c,0x3c12f200);need(0x800fa690,0x36520002);need(0x800fa694,0x241144e8)
 need(0x80102bd8,0x0040f809) # indirect registration, not an exhausted caller proof
 ranges={'start_registration':(0x800fa668,0x800fa898),'tick_mode':(0x800fbc28,0x800fbd70),'native_tick':(0x800fa978,0x800fabe8),
         'flush':(0x800fdcc8,0x800fe120),'tick_callback_wrappers':(0x800fa8d8,0x800fa96c)}
 hashes={k:hashlib.sha256(data[a-0x80010000+0x800:b-0x80010000+0x800]).hexdigest()for k,(a,b)in ranges.items()}
 # Explicit cadence scenario, not a measurement or enabled scheduling policy.
 phase=0;counts=[]
 for _ in range(60):
  phase+=44100;counts.append(phase//(88*60));phase%=88*60
 assert set(counts)=={8,9} and sum(counts)==501 and phase==720
 # Existing own-bit release semantics erase an unflushed KON. This model
 # demonstrates why source-step batching is not automatically audible-safe.
 own=1<<3;foreign=1<<12;kon=foreign|own;kof=0
 kon &= ~own;kof |= own
 assert kon==foreign and kof==own
 return dict(scope='static original/native-tail boundary and mathematical batching counterexample; no IRQ safety or playback acceptance',
  executable_sha256=SHA,region_sha256=hashes,
  verified=dict(game_tick_mode=1,nominal_ntsc_tick_rate=60,
   callback_initial='0x800fa978',tail='0x800fabb0',normal_flush_precedes_tail=True,
   busy_reentrant_branch_skips_tail=True,empty_slot_branch_reaches_tail=True,
   current_start_uses_registration='0x80102bbc via internal mode5 flag1',
   alternative_root_counter_setup_not_current_start=True,
   registration_dispatch_is_indirect=True),
  explicit_scenario=dict(source_rate_numerator=44100,source_period_samples=88,assumed_tail_hz=60,
   source_calls_per_tail_min=min(counts),source_calls_per_tail_max=max(counts),source_calls_per_60_tails=sum(counts),
   residual_numerator=phase,unflushed_owned_kon_can_be_cancelled=True,foreign_masks_preserved_in_counterexample=True),
  not_established=['Actual successful tail cadence and skip frequency during game transitions.',
   'IRQ state at every indirect callback entry and exhaustive external VM caller coverage.',
   'Worst-case bounded layer/native work in the existing audio callback.',
   'Audible short-note policy across multiple source updates before next native Flush.'],
  implementation_decision='Do not enable a new IRQ, add global Flush, or bind multi-step source clock to production based on this audit alone.')

def main():
 report=audit((ROOT/'private/inputs/ps-f/files/SLPS_017.27').read_bytes())
 (ROOT/'manifests/layer-irq-boundary.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report['verified'],indent=2))
if __name__=='__main__':main()
