#!/usr/bin/env python3
"""Self-authored metadata-only SS tone-bank geometry inspector.
Reference: VGMTrans SegSatInstrSet.{cpp,h} read only; no renderer/converter.
ADPCM size estimates assume 28 PCM frames per 16-byte PS1 block; exclude
loop preparation, sample guards, VAB overhead and playback/reverb reservations.
"""
import argparse,collections,json,struct
from pathlib import Path

def region(d,o,bank_end):
 if o+32>len(d):raise ValueError('truncated region')
 lo,hi,flags,fmt=d[o:o+4];bps=1 if fmt&16 else 2
 rel=struct.unpack_from('>I',d,o+2)[0]&0x7ffff
 if bps==2:rel &= ~1
 loop_start,frames,a,b=struct.unpack_from('>4H',d,o+6)
 valid=lo!=255 and lo<=hi and rel>0
 return dict(region_offset=o,key_low=lo,key_high=hi,valid=valid,sample_relative_offset=rel,pcm_bits=bps*8,pcm_frames=frames,pcm_bytes=frames*bps,loop_start_frames=loop_start,loop_mode=['off','forward','reverse','pingpong'][(fmt>>5)&3],sample_in_bounds=rel+frames*bps<=bank_end,loop_geometry_valid=loop_start<=frames,estimated_adpcm_bytes=((frames+27)//28)*16,loop_start_aligned28=loop_start%28==0,loop_end_aligned28=frames%28==0,unity_key=d[o+25],fine_tune_cents=struct.unpack_from('b',d,o+26)[0]/128*50,adsr=dict(attack=a&31,decay1=a>>6&31,decay2=a>>11&31,release=b&31,decay_level=b>>5&31,key_rate_scale_reference=b>>10&31),enable_peg=bool(flags&128),enable_plfo=bool(flags&64),modulation_flags=d[o+14],total_level=d[o+15],lfo_frequency=d[o+20]>>2&31,pitch_lfo_depth=d[o+21]>>5,amp_lfo_depth=d[o+21]&7,effect_send_byte=d[o+23],direct_level=d[o+24]>>5,direct_pan=d[o+24]&31,velocity_table=d[o+29],peg_table=d[o+30],plfo_table=d[o+31])

def inspect(d):
 mix,vel,peg,plfo,first=struct.unpack_from('>5H',d)
 if not (8<=mix<vel<peg<plfo<=first<len(d)) or (mix-8)%2:raise ValueError('invalid table geometry')
 if (vel-mix)%18 or (peg-vel)%10 or (plfo-peg)%10 or (first-plfo)%4:raise ValueError('table size mismatch')
 num=(mix-8)//2;instruments=[];samples={};warnings=[]
 for i in range(num):
  p=struct.unpack_from('>H',d,8+2*i)[0]
  if p+4>len(d):raise ValueError('instrument pointer out of bounds')
  nr=d[p+2]+1
  if p+4+32*nr>len(d):raise ValueError('instrument geometry exceeds bank')
  regs=[region(d,p+4+j*32,len(d)) for j in range(nr)]
  for r in regs:
   if not r['valid']:continue
   if not r['sample_in_bounds'] or not r['loop_geometry_valid']:warnings.append(dict(instrument=i,region_offset=r['region_offset'],reason='invalid sample or loop geometry'))
   k=(r['sample_relative_offset'],r['pcm_bits'],r['pcm_frames'])
   samples[k]=dict(offset=k[0],pcm_bits=k[1],frames=k[2],pcm_bytes=r['pcm_bytes'],estimated_adpcm_bytes=r['estimated_adpcm_bytes'])
  instruments.append(dict(program=i,offset=p,pitchbend_range=d[p],portamento=d[p+1],volume_bias=struct.unpack_from('b',d,p+3)[0],regions=regs))
 regs=[r for ins in instruments for r in ins['regions'] if r['valid']]
 return dict(instrument_count=num,instruments=instruments,unique_sample_geometries=list(samples.values()),sum_unique_pcm_bytes=sum(s['pcm_bytes'] for s in samples.values()),sum_estimated_adpcm_bytes=sum(s['estimated_adpcm_bytes'] for s in samples.values()),region_count=len(regs),loop_modes=dict(collections.Counter(r['loop_mode'] for r in regs)),pcm_types=dict(collections.Counter(r['pcm_bits'] for r in regs)),unaligned_loop_regions=sum(r['loop_mode']!='off' and not(r['loop_start_aligned28'] and r['loop_end_aligned28']) for r in regs),peg_regions=sum(r['enable_peg'] for r in regs),plfo_regions=sum(r['enable_plfo'] for r in regs),nonzero_effect_routing_regions=sum(bool(r['effect_send_byte']) for r in regs),warnings=warnings)

def polyphony(notes,bank):
 edges=[];unresolved=[]
 for n in notes:
  if n['velocity']==0:continue
  p=n['program'];candidates=[]
  if n['bank']==0 and p<len(bank['instruments']):candidates=[r for r in bank['instruments'][p]['regions'] if r['valid'] and r['key_low']<=n['key']<=r['key_high']]
  if not candidates:unresolved.append(dict(offset=n['offset'],program=p,bank=n['bank'],key=n['key']))
  # Notes only; not exact voices. Regions may select, not stack; expose both.
  edges.extend([(n['tick'],1),(n['tick']+n['duration'],-1)])
 total=peak=0
 for t,delta in sorted(edges):total+=delta;peak=max(peak,total)
 return dict(peak_gate_overlap_excluding_release_sustain_and_loop_carry=peak,unresolved_note_regions=unresolved)

def tests():
 d=bytearray(80);d[0:2]=bytes([0,127]);d[3]=0x30;struct.pack_into('>H',d,4,40);struct.pack_into('>HH',d,6,28,56)
 r=region(d,0,100);assert r['pcm_bits']==8 and r['loop_mode']=='forward' and r['estimated_adpcm_bytes']==32
 d[3]=0;struct.pack_into('>H',d,4,41);r=region(d,0,200);assert r['sample_relative_offset']==40 and r['pcm_bytes']==112
 assert polyphony([dict(tick=0,duration=10,velocity=1,program=0,bank=0,key=60,offset=0),dict(tick=10,duration=10,velocity=1,program=0,bank=0,key=60,offset=1)],{'instruments':[]})['peak_gate_overlap_excluding_release_sustain_and_loop_carry']==1

def main():
 p=argparse.ArgumentParser();p.add_argument('bgm',type=Path);p.add_argument('--sequences',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();tests()
 d=a.bgm.read_bytes();seqs=json.loads(a.sequences.read_text())['records'];out=[]
 for i in range(struct.unpack_from('>I',d)[0]//16):
  start,end=struct.unpack_from('>2I',d,i*16);bank=inspect(d[start:end]);bank.update(archive_record_index=i,title=None,tone_offset=start,tone_size=end-start,**polyphony(seqs[i]['notes'],bank));out.append(bank)
 a.output.write_text(json.dumps(dict(scope='geometry and minimum storage estimate only, not converted audio or fidelity guarantee',synthetic_tests_passed=3,records=out),separators=(',',':'))+'\n')
 for b in out:print(b['archive_record_index'],b['instrument_count'],b['region_count'],b['sum_unique_pcm_bytes'],b['sum_estimated_adpcm_bytes'],b['peak_gate_overlap_excluding_release_sustain_and_loop_carry'],len(b['unresolved_note_regions']),len(b['warnings']))
if __name__=='__main__':main()
