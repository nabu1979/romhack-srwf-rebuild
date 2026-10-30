"""Rate1760/55:128 variant of reviewed isolated route, pure in-memory only."""
from pathlib import Path
from fractions import Fraction
from math import ceil
import copy, struct, sys
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
import route_plan as base, derive_profile

PITCH=1760
RATIO=Fraction(PITCH,4096)
RATE=Fraction(44100)*RATIO

def plan():
 p=copy.deepcopy(base.load());p['native_pitch']=PITCH;p.pop('stored_rate',None)
 p['stored_rate_hz']={'numerator':RATE.numerator,'denominator':RATE.denominator}
 p['resample_ratio']=[RATIO.numerator,RATIO.denominator]
 p['stored_rate']=[44100*RATIO.numerator,RATIO.denominator]
 for entry in p['routes']:
  entry.pop('half_rate_frames')
  source_frames=entry['gate_frames_nominal']+entry['source_release_bound_frames']
  entry['stored_frames']=ceil(source_frames*RATIO)
  entry['half_rate_frames']=entry['stored_frames'] # compatibility alias ONLY; actual rate is55/128
  entry['proposed_adpcm_bytes']=16*ceil(Fraction(entry['stored_frames'],28))+16
 p['sample_bytes']=sum(x['proposed_adpcm_bytes']for x in p['routes'])
 p['limits'].append('Rate1760 Nyquist 9474.609375Hz; frequency-band, source-slot-phase and KOFF timing differ or remain unproven.')
 return p

def load():return plan()

def metadata(data,p):
 if base.sha(data)!=derive_profile.PINS['metadata-14.bin'] or len(data)!=272:raise ValueError('metadata identity')
 if struct.unpack_from('<IIHHbBBB',data,13*16)!=(840,839,0x7de0,0,0,84,0,0):raise ValueError('source metadata')
 if p['native_pitch']!=PITCH or len(p['routes'])!=3:raise ValueError('rate1760 identity')
 return data+struct.pack('<IIHHbBBB',110,181,0x7d00,PITCH,0,84,78,1)*3
