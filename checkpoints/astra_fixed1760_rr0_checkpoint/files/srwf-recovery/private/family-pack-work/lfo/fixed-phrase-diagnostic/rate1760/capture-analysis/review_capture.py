"""Read-only input review; outputs contain hashes and scalar diagnostics only.
No listening, per-window fit, timewarp, audio gain normalization or asset changes.
"""
from pathlib import Path
import hashlib,json,math,sys,wave
import numpy as np
from scipy.signal import welch
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work')
ROOT=P.parents[2]; OUT=Path('/tmp/fixed1760-audio-review')
sys.path[:0]=[str(P/'reference-audio'),str(P.parent/'effect-diagnostic')]
from compare_audio import read,compare
from compare_features import metrics
FS=44100
rpath=P/'reference-audio/record-14/ss-record14.wav'
opath=P/'build-01/duckstation-family-record14.wav'
npath=P/'lfo/fixed-phrase-diagnostic/rate1760/runtime-media-v1/fixed1760-uninterrupted.wav'
EXPECTED={rpath:'c86040ad1b218d5537d61e21952d5d1c533348c0508334be8e92ee0636abc887',opath:'baf66e06edd924c6b607191f90270510c8e4d5addc829de711699b929398dc9b',npath:'7a76b8aa9496016131455e6b4f04cd009a706781258ee84c16790468e4889f8b'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):
 d=dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
 with wave.open(str(p)) as w:d.update(channels=w.getnchannels(),sample_width_bytes=w.getsampwidth(),sample_rate=w.getframerate(),frames=w.getnframes(),seconds=w.getnframes()/w.getframerate())
 return d
for p,h in EXPECTED.items():assert sha(p)==h
r,o,n=map(read,(rpath,opath,npath))
new=compare(r,n);old=compare(r,o)
assert new['capture_start_seconds']==19.64 and old['capture_start_seconds']==22.04
baseline=json.loads((P/'reference-audio/record-14/shift-only-comparison.json').read_text())
for k,v in old.items():assert v==baseline[k],(k,v,baseline[k])
# Freeze shifts here. Every subsequent window uses these without local fitting.
SHIFTS={'source':0,'old_alias':22.04,'fixed1760':19.64}
arrays={'source':r,'old_alias':o,'fixed1760':n}
def window(kind,lo,hi):
 count=round((hi-lo)*FS);at=round((lo+SHIFTS[kind])*FS)
 assert at>=0 and at+count<=len(arrays[kind]);return arrays[kind][at:at+count]
def welch_pair(a,b):
 f,pa=welch(a,FS,nperseg=8192,axis=0);_,pb=welch(b,FS,nperseg=8192,axis=0)
 pa=pa.sum(axis=1);pb=pb.sum(axis=1)
 bands=[]
 for lo,hi in [(0,200),(200,1000),(1000,3000),(3000,8000),(8000,16000),(16000,22051)]:
  k=(f>=lo)&(f<hi);a=float(pa[k].sum());b=float(pb[k].sum());bands.append(dict(hz=[lo,hi],new_over_old_db=10*math.log10(b/a)))
 return dict(protocol='unscaled stereo-power Welch8192; averaging only, no lag or gain fit',power_spectrum_cosine=float(pa@pb/np.linalg.norm(pa)/np.linalg.norm(pb)),bands=bands)
coverage=json.loads((P/'reference-audio/record-14/feature-window-comparison.json').read_text())
windows=[]
for name,w in zip('ABC',coverage['feature_windows']):
 lo,hi=w['reference_interval_s'];a,b,c=[window(k,lo,hi)for k in SHIFTS]
 windows.append(dict(phrase=name,slot=w['slot'],source_interval_s=[lo,hi],old_alias_interval_s=[lo+22.04,hi+22.04],fixed1760_interval_s=[lo+19.64,hi+19.64],source_vs_old=metrics(a,b),source_vs_new=metrics(a,c),old_vs_new=welch_pair(b,c)))
controls=[]
for lo,hi in [(14,16),(20,22),(35,37)]:
 controls.append(dict(source_interval_s=[lo,hi],reason='outside three affected gate+source-tail extents, still polyphonic not isolated',old_vs_new=welch_pair(window('old_alias',lo,hi),window('fixed1760',lo,hi))))
G=P/'lfo/fixed-phrase-diagnostic';N=G/'rate1760';M=N/'generated-final'
sm=json.loads((G/'generated-final/manifest.json').read_text());nm=json.loads((M/'manifest.json').read_text());build=json.loads((N/'linked-diagnostic-v1/build.json').read_text());media=json.loads((N/'runtime-media-v1/media-validation.json').read_text())
assert sha(G/'generated-final/manifest.json')==nm['frozen_source_manifest_sha256']
assert sm['identity_sha256']==nm['frozen_source_identity']
assert sha(M/'manifest.json')==build['phrase_manifest_sha256']==media['generator_manifest_sha256']
assert build['candidate_identity']==media['candidate_identity']
assert sm['source_sha256']['BGM.BIN']==json.loads((P/'reference-audio/record-14/contract.json').read_text())['bgm_sha256']
inputs=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
for filename in ['BGM.BIN','SDDRVS.TSK']:assert sha(inputs/filename)==sm['source_sha256'][filename]
phrasechecks=[]
for sr,nr in zip(sm['phrases'],nm['phrases']):
 name=nr['name'];src=G/'generated-final'/f'phrase-{name}-source-44100.pcm16le'
 assert sha(src)==sr['files'][src.name]['sha256']
 for fn,inf in nr['files'].items():assert (M/fn).stat().st_size==inf['bytes'] and sha(M/fn)==inf['sha256'],fn
 x=np.fromfile(src,'<i2').astype(float);f=np.fft.rfftfreq(len(x),1/FS);z=np.fft.rfft(x*np.hanning(len(x)));pow=abs(z)**2
 high=float(pow[f>=9400].sum()/pow.sum())
 phrasechecks.append(dict(phrase=name,derived_program=nr['route']['derived_native_program'],derived_sample=nr['route']['derived_sample'],source_raw_sha256=sha(src),adpcm_sha256=sha(M/f'phrase-{name}.adpcm'),source_raw_pre_envelope_power_fraction_at_or_above9400Hz=high,bandlimited_reconstruction_vs_raw_source=nr['bandlimited_reconstruction_vs_source'],pinned_gaussian_vs_raw_source=nr['pinned_gaussian_vs_source']))
bank=(N/'linked-diagnostic-v1/samples.adpcm').read_bytes();assert len(bank)==242464
assert hashlib.sha256(bank).hexdigest()==build['bank']['vb_sha256']
assert hashlib.sha256(bank[:95088]).hexdigest()==sm['retained_old_bank']['sha256']
assert bank[95088:]==b''.join((M/f'phrase-{name}.adpcm').read_bytes()for name in'ABC')
result=dict(verdict='NEEDS_BOUNDED_PHYSICAL_KEYON_IDENTITY_THEN_AUDIO_COMPARISON_NOT_ARCHITECTURAL_REJECTION',inputs=[info(x)for x in EXPECTED],protocol=dict(alignment='One full-reference20ms grid global offset, equal log-envelope/chroma objective; no per-window fitting or timewarp',audio_gain='Original signed16 samples divided by32768 for numeric units only; no audio gain fit/normalization',cosine='Dimensionless analytical statistic, not rescaled audio',frozen_shifts_s=SHIFTS,comparison_code_sha256=sha(P.parent/'effect-diagnostic/compare_audio.py'),window_code_sha256=sha(P/'reference-audio/compare_features.py')),wholephrase=dict(old_alias=old,fixed1760=new),affected_windows=windows,control_windows=controls,source_and_intended_artifact_correspondence=dict(all_checked=True,source_manifest_sha256=sha(G/'generated-final/manifest.json'),rate1760_manifest_sha256=sha(M/'manifest.json'),candidate_identity=build['candidate_identity'],bank_bytes=len(bank),bank_sha256=hashlib.sha256(bank).hexdigest(),retained95088_prefix_and_appended_ABC_exact=True,phrases=phrasechecks),interpretation=['Near-identical old/new mixed spectra do not establish material audible fast-LFO improvement or failure. Affected voice may be masked, not active, or physically misrouted.','Media/manifest source binding proves intended assets, not actual native derived-program17/18/19 KeyOn or pitch1760.','Source driver reference is isolated reconstructed emulator state, not full-game/hardware recording; source DSP/mixer differs.','Chosen phase0/timer1 resets each fixed phrase, whereas source LFO is free-running without reset. Raw model delay/interpolation SNR is not an audibility verdict.','No actual listening, no GUI, no installs, no external publication and no source/repository writes.'],next_small_diagnostic=dict(action='Observe actual native/SPU KeyOn for affected A then B/C ifAvalid',targets=['A derived program/sample17 at nominal score+.650s','B derived program/sample18 at nominal score+8.415s','C derived program/sample19 at nominal score+29.353s'],evidence=['actual native program/sample index and expected bank address','SPU pitch1760 maintained','nonzero voice volume/ADSR and KeyOn/KeyOff lifetime','current selected No17/SS14 and exact candidate binding'],stop='If first affected A routes incorrectly, stop quality inference and diagnose route; if all3 route correctly, exact unscaled source/alias/new affected A/B/C listening comparison is the next gate, not another broad architecture experiment'))
(OUT/'capture-review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(verdict=result['verdict'],wholephrase=result['wholephrase'],source_correspondence=result['source_and_intended_artifact_correspondence'],window_summary=[dict(phrase=w['phrase'],source_old_cos=w['source_vs_old']['power_spectrum_cosine'],source_new_cos=w['source_vs_new']['power_spectrum_cosine'],old_new_welch_cos=w['old_vs_new']['power_spectrum_cosine'])for w in windows]),indent=2))
