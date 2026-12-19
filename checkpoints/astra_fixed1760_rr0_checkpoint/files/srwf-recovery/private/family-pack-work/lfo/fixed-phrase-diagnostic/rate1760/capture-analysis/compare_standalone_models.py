"""Read-only scalar standalone models, not actual playback or perceived quality.
All audio arrays stay in memory. Hashes/scalars only written under /tmp.
Zero fixed model origin; no alignment/gain fit.60Hz hold is idealized, not captured.
"""
from pathlib import Path
import hashlib,json,sys,re,math
import numpy as np
from scipy.signal import welch,stft
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work')
G=P/'lfo/fixed-phrase-diagnostic';N=G/'rate1760';ROOT=P.parents[2]
sys.path[:0]=[str(N),str(ROOT/'srwf-recovery/private/astra-common-converter/lfo')]
import pinned_spu1760 as pinned
from scsp_lfo import Config,State,sample,spu_pitch,pitch_add
FS=44100
C=ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-14'
sm=json.loads((G/'generated-final/manifest.json').read_text());nm=json.loads((N/'generated-final/manifest.json').read_text());im=json.loads((C/'instruments.json').read_text());cm=json.loads((C/'compile-report.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((G/'generated-final/manifest.json').read_bytes())=='9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43'
assert sha((N/'generated-final/manifest.json').read_bytes())=='0b3fe3012d8e13970b5496622790fe4fb47142d51447b63035ce38e43c59e795'
assert sha(Path(pinned.__file__).read_bytes())=='5ba2dd2a0948bf5276085da7ad10e3a6d92b5e7ce756e06c9dc75e25a95a1035'
assert sha((C/'instruments.json').read_bytes())==cm['files']['instruments.json']['sha256']
bank=(C/'samples.adpcm').read_bytes();assert sha(bank)==cm['files']['samples.adpcm']['sha256']
i=im['samples'][13];adpcm=bank[i['bank_offset']:i['bank_offset']+i['adpcm_size']];assert sha(adpcm)==i['sha256']
source=pinned.original();start=source.index('static constexpr std::array<s16, 0x200> gauss = {{');body=source[start:].split('{{',1)[1].split('}};',1)[0];body=re.sub(r'//[^\n]*','',body);table=np.array([int(v.strip(),0)for v in body.split(',')if v.strip()],dtype=np.int64)
assert len(table)==512
# Stateful exact pinned DecodeBlock output through repeated physical sample blocks.
# First repeat block uses filter0, as authenticated sample encoding contract says.
def decode_loop(frames):
 out=[];at=0;history=(0,0);loop=i['loop_relative_byte_offset']
 while len(out)<frames:
  block=adpcm[at:at+16];samples,history=pinned.decode_block(block,history);out.extend(samples)
  assert len(block)==16
  if block[1]&1:
   assert block[1]&2;at=loop
  else:at+=16
  assert 0<=at<len(adpcm)
 return np.array(out,dtype=np.int64)
def scalar_native_variable(pitches):
 # Same four-frame silence, counter3<<12 and product arithmetic as reviewed1760.
 pos=np.r_[0,np.cumsum(pitches[4:-1],dtype=np.int64)];idx=3+(pos>>12);frac=(pos>>4)&255
 d=decode_loop(int(idx.max()+1));out=np.zeros(len(pitches),np.int64)
 vals=(d[idx-3]*table[255-frac])>>14
 vals+=(d[idx-2]*table[511-frac])>>14
 vals+=(d[idx-1]*table[256+frac])>>14
 vals+=(d[idx]*table[frac])>>14
 out[4:]=vals>>1
 return out

def diag(a,b):
 a=a.astype(float);b=b.astype(float);err=b-a;power=np.mean(a*a);mse=np.mean(err*err)
 f,pa=welch(a,FS,nperseg=8192);_,pb=welch(b,FS,nperseg=8192)
 k=(f>=200)&(f<7600);den=np.linalg.norm(pa[k])*np.linalg.norm(pb[k])
 # Timefrequency equality without per-frame/window fitting; shape512-bin slabs,
 # raw power error and global cosine include the supplied nominal trajectory.
 fs,t,za=stft(a,FS,nperseg=2048,noverlap=1536,boundary=None);_,_,zb=stft(b,FS,nperseg=2048,noverlap=1536,boundary=None)
 mask=(fs>=200)&(fs<7600);xa=abs(za[mask])**2;xb=abs(zb[mask])**2
 return dict(frames=len(a),rms_source=float(np.sqrt(power)),rms_actual=float(np.sqrt(np.mean(b*b))),unaligned_waveform_snr_db=float(10*np.log10(power/mse)),welch200_7600_power_cosine=float(pa[k]@pb[k]/den),timefrequency200_7600_power_cosine=float(np.vdot(xa,xb)/(np.linalg.norm(xa)*np.linalg.norm(xb))),power_band200_7600_actual_over_source_db=float(10*np.log10(pb[k].sum()/pa[k].sum())))
constant=np.full(10000,1760,dtype=np.int64)
ref,_=pinned.gaussian(decode_loop(5000),10000,1760)
assert np.array_equal(ref,scalar_native_variable(constant))
rows=[]
cfg=Config(31,1,7,0,0)
for sr,nr in zip(sm['phrases'],nm['phrases']):
 name=nr['name'];frames=nr['route']['gate_frames_nominal'];path=G/'generated-final'/f'phrase-{name}-source-44100.pcm16le';raw=np.frombuffer(path.read_bytes(),'<i2');assert sha(path.read_bytes())==sr['files'][path.name]['sha256']
 pp=G/'generated-final/oracle-private'/f'{name}-pitch-private.u16le';pitches=np.frombuffer(pp.read_bytes(),'<u2');assert len(pitches)==nr['source_frames']
 expected_pitch=np.empty(len(pitches),np.uint16);events=sr['trajectory']['events']
 for j,e in enumerate(events):
  stop=events[j+1]['frame']if j+1<len(events)else len(pitches)
  expected_pitch[e['frame']:stop]=e['source_pitch_register']
 assert np.array_equal(pitches,expected_pitch),'frozen authenticated trajectory identity'
 st=State();targets=[]
 for reg in pitches:
  st,val=sample(st,cfg,int(reg),0);targets.append(spu_pitch(val['source_step_q14'],840,839))
 targets=np.array(targets,dtype=np.int64);held=targets[(np.arange(len(targets))//735)*735]
 alias=scalar_native_variable(held)
 # Isolate cadence only: exact per-frame bends, held square oscillator counter.
 plfo_only=[]
 for at,reg in enumerate(pitches):
  reg=int(reg);counter=((at//735)*735)&255
  add=pitch_add(cfg,counter,reg,0);step=(((1024^(reg&2047))+add)<<(((reg>>11)&15)^8))>>4
  plfo_only.append(spu_pitch(step,840,839))
 plfo_only=np.array(plfo_only,dtype=np.int64);alias_plfo_only=scalar_native_variable(plfo_only)
 fixedpath=N/'generated-final'/f'phrase-{name}-gaussian-44100.pcm16le';fixed=np.frombuffer(fixedpath.read_bytes(),'<i2');assert sha(fixedpath.read_bytes())==nr['files'][fixedpath.name]['sha256']
 rows.append(dict(phrase=name,gate_frames=frames,source_raw_sha256=sha(path.read_bytes()),native_alias_model_sha256=sha(alias.astype('<i2').tobytes()),fixed1760_model_sha256=sha(fixedpath.read_bytes()),ideal735_hold_unequal_pitch_fraction=float(np.count_nonzero(held[:frames]!=targets[:frames])/frames),old_alias_scalar_native_vs_raw_source=diag(raw[:frames],alias[:frames]),cadence_only_exact_bends_alias_vs_raw_source=diag(raw[:frames],alias_plfo_only[:frames]),cadence_only_unequal_pitch_fraction=float(np.count_nonzero(plfo_only[:frames]!=targets[:frames])/frames),fixed1760_scalar_native_vs_raw_source=diag(raw[:frames],fixed[:frames])))
 # Five predeclared cadence phases, not a fit and not an exhaustive bound.
 variants=[]
 for first in (1,184,368,552,735):
  vals=[]
  for at,reg in enumerate(pitches[:frames]):
   observed=0 if at<first else first+((at-first)//735)*735
   reg=int(reg);add=pitch_add(cfg,observed&255,reg,0);step=(((1024^(reg&2047))+add)<<(((reg>>11)&15)^8))>>4
   vals.append(spu_pitch(step,840,839))
  v=scalar_native_variable(np.array(vals,dtype=np.int64));d=diag(raw[:frames],v)
  variants.append(dict(first_post_onset_callback_frame=first,timefrequency200_7600_power_cosine=d['timefrequency200_7600_power_cosine'],unaligned_waveform_snr_db=d['unaligned_waveform_snr_db']))
 rows[-1]['cadence_only_predeclared_callback_phase_variants']=variants
 print(json.dumps(rows[-1]),flush=True)
result=dict(status='PAIRED_IDEALIZED_STANDALONE_SCALAR_MODELS_NOT_RUNTIME_OR_LISTENING_ACCEPTANCE',origin='Same source chosen counter0/timer1 and supplied nominal bend trajectory; zero fixed model origin; no fit or normalization',old='Authenticated baseline sample13ADPCM, exact pinned stateful decoder+loop,840/839 pitch conversion; source pitch targets sampled/held every735frames from noteorigin; ideal60Hzhold, NOT captured physical callback/control timing',new='Authenticated saved exact pinned decoded+Gaussian1760waveform',excluded=['ADSR','velocity/TL/master/pan/gain','reverb/DSP','actual SPU execution','free-running source phase','physical Flush and score callback phase','captured control-onset timing'],cadence_only_variant='Same held oscillator counter but current exact source pitch/bend on every frame; generous isolated PLFO-cadence comparison, not physical native implementation',constant_pitch_1760_10000_frame_gaussian_differential_mismatches=0,source_sample13_adpcm_sha256=sha(adpcm),pinned_spu_source_sha256=pinned.SOURCE_SHA,rows=rows)
Path('/tmp/fixed1760-audio-review/standalone-model-review.json').write_text(json.dumps(result,indent=2)+'\n')
