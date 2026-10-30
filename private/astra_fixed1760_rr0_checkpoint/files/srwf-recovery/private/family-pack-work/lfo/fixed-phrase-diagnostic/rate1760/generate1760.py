"""Private1760/55:128 candidate; frozen2048 evidence is read-only input.

No SCSP oracle regeneration or new source carrier trajectory. No gain/phase fit,
amplitude envelope, musical gain, media, runtime or default modification.
"""
from fractions import Fraction
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
import scipy
from scipy.signal import firwin,freqz,resample_poly

P=Path(__file__).resolve().parent;BASE=P.parent
sys.path.insert(0,str(BASE))
import generate_phrases as old
import route1760
import pinned_spu1760 as spu

FROZEN=BASE/'generated-final'
FROZEN_MANIFEST_SHA='9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43'
FROZEN_IDENTITY='b114a6299e6ba3781b3729fba9efd61eb17982ac2c1f21161b493051e8b489ce'
ROUTE_SHA='acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238'
PITCH=1760
RATIO=Fraction(55,128)
STORED_RATE=Fraction(44100)*RATIO
UPSAMPLED_RATE=44100*55
TAPS=14081
CUTOFF=8500.0
PASSBAND_END=7600.0
STOPBAND_START=9400.0
BETA=8.6
NATIVE_RELEASE=22264
POLICY='record14_three_chosen_phase_full_source_tail_rate1760_diagnostic_v1'

def sha(x):return hashlib.sha256(x).hexdigest()
def require(x,msg):
    if not x:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def snapshot_frozen():
    paths=[p for p in FROZEN.rglob('*') if p.is_file()]
    paths += [BASE/n for n in ('generate_phrases.py','source_oracle.py','test_generate_phrases.py',
        'GENERATOR_README.md','GENERATOR_STATUS.md','GENERATOR_MANIFEST.json',
        'generation-final.log','generation-final-O.log','tests-generator.log','tests-generator-O.log','generator-reproducibility.json')]
    return {str(p.relative_to(BASE)):sha(p.read_bytes()) for p in sorted(paths)}
def authenticated_inputs():
    frozen_blob=(FROZEN/'manifest.json').read_bytes()
    require(sha(frozen_blob)==FROZEN_MANIFEST_SHA,'frozen2048 manifest file identity')
    manifest=json.loads(frozen_blob)
    require(manifest['identity_sha256']==FROZEN_IDENTITY and sha(canonical({k:v for k,v in manifest.items()if k!='identity_sha256'}))==FROZEN_IDENTITY,'frozen2048 manifest contents identity')
    require(manifest['explicit_phase']['counter']==0 and manifest['explicit_phase']['timer']==1,'frozen carrier phase')
    require(sha((P/'route1760.py').read_bytes())==ROUTE_SHA,'rate1760 route source identity')
    for name,digest in manifest['dependencies_sha256'].items():
        require(sha((old.ROOT/name).read_bytes())==digest,'frozen source/dependency changed: '+name)
    _,_,_,_,_,baseplan,bank=old.authenticate()
    plan=route1760.load()
    require(plan['native_pitch']==PITCH and plan['resample_ratio']==[55,128] and plan['stored_rate']==[2425500,128],'rate1760 rational pitch/rate identity')
    raw=[]
    require(len(plan['routes'])==len(manifest['phrases'])==3,'three phrase scope')
    for row,route,original_route in zip(manifest['phrases'],plan['routes'],baseplan['routes']):
        require(row['route']==original_route,'frozen route does not match current authenticated source')
        require(all(route[k]==original_route[k] for k in ('source_event_order','tick','duration','channel','key','velocity','source_program','source_region','source_sample','wire','gate_frames_nominal','source_release_bound_frames','control_context')),'rate1760 immutable trajectory differs')
        name='phrase-'+row['name']+'-source-44100.pcm16le';data=(FROZEN/name).read_bytes()
        require(sha(data)==row['files'][name]['sha256']==row['source_oracle']['raw_waveform_sha256'],'frozen raw source/oracle identity')
        pcm=np.frombuffer(data,dtype='<i2').copy()
        require(len(pcm)==row['source_frames']==route['gate_frames_nominal']+65474,'retained full source tail extent')
        require(route['stored_frames']==math.ceil(len(pcm)*RATIO),'rate1760 stored frame count')
        raw.append(pcm)
    return manifest,plan,raw,bank

def kernel():
    return firwin(TAPS,CUTOFF,window=('kaiser',BETA),fs=UPSAMPLED_RATE,scale=True)
def filter_metadata(h):
    f,response=freqz(h,worN=1048576,fs=UPSAMPLED_RATE)
    stop=float(abs(response[f>=STOPBAND_START]).max());error=float(abs(abs(response[f<=PASSBAND_END])-1).max())
    require(STOPBAND_START<float(STORED_RATE/2) and stop<1e-4 and error<1e-3,'rate1760 antialias response domain')
    half=(len(h)-1)//2;pre_pad=128-half%128;pre_remove=(half+pre_pad)//128
    require(half==7040 and Fraction(half,55)==128 and Fraction(half,128)==55,'rational group delay')
    return dict(method='scipy.signal.resample_poly explicit FIR',ratio=[55,128],
        source_rate=[44100,1],stored_rate=[STORED_RATE.numerator,STORED_RATE.denominator],
        upsampled_rate=UPSAMPLED_RATE,taps=len(h),cutoff_hz=CUTOFF,window='Kaiser',beta=BETA,
        passband_end_hz=PASSBAND_END,stopband_start_hz=STOPBAND_START,
        stored_nyquist_hz=float(STORED_RATE/2),max_stopband_amplitude=stop,max_passband_amplitude_error=error,
        kernel_f64le_sha256=sha(np.asarray(h,dtype='<f8').tobytes()),
        group_delay_upsampled_ticks=half,group_delay_source_frames=[128,1],group_delay_stored_frames=[55,1],
        scipy_prepad_upsampled_ticks=pre_pad,scipy_removed_stored_frames=pre_remove,
        phase_alignment='output j centered at source j*128/55; nominal group delay removed',
        padtype='constant zero; start/end transient explicitly approximate',
        gain='unity DC filter only; no musical normalization or gain fit')
def resample_raw(raw,h):
    require(0<len(raw)<=old.MAX_SOURCE_FRAMES,'source extent bound')
    result=resample_poly(np.asarray(raw,dtype=np.float64),55,128,window=h,padtype='constant')
    require(len(result)==math.ceil(len(raw)*RATIO),'polyphase output length')
    return old.quantize_no_clamp(result)
def save_file(output,name,data,files):
    (output/name).write_bytes(data);files[name]=dict(bytes=len(data),sha256=sha(data))
def gaussian_file(output,name,decoded,raw,pitch,files):
    values,meta=spu.gaussian(decoded,len(raw),pitch)
    save_file(output,name+'-gaussian-44100.pcm16le',old.pcm_bytes(values),files)
    old.write_wav(output/(name+'-gaussian-44100.wav'),values,44100)
    blob=(output/(name+'-gaussian-44100.wav')).read_bytes();files[name+'-gaussian-44100.wav']=dict(bytes=len(blob),sha256=sha(blob))
    return old.metrics(raw,values),meta

def correct2048(output,frozen,raws,exe):
    output.mkdir();rows=[]
    for source_row,raw in zip(frozen['phrases'],raws):
        name='phrase-'+source_row['name'];encoded=(FROZEN/(name+'.adpcm')).read_bytes()
        require(sha(encoded)==source_row['files'][name+'.adpcm']['sha256'],'frozen2048 encoded identity')
        fullframes=len(encoded)//16*28
        exact=spu.decode_oneshot(encoded,fullframes)
        differential=spu.compare_decoder(exe,output,name,encoded,exact)
        stored=np.fromfile(FROZEN/(name+'-stored-22050.pcm16le'),dtype='<i2')
        model=old.decode_playback(encoded,fullframes)
        files={};save_file(output,name+'-pinned-decoded-22050.pcm16le',old.pcm_bytes(exact),files)
        gaussian_metrics,gaussian_meta=gaussian_file(output,name,exact,raw,2048,files)
        rows.append(dict(name=source_row['name'],native_pitch=2048,
            frozen_adpcm_sha256=sha(encoded),decoder_differential=differential,
            encoder_model_vs_exact_decoder=old.metrics(model,exact),
            pinned_target_decoded_vs_filtered=old.metrics(stored,exact[:len(stored)]),
            corrected_pinned_gaussian_vs_source=gaussian_metrics,gaussian=gaussian_meta,files=files))
    report=dict(status='READ_ONLY_CORRECTION_OF_FROZEN2048_DECODER_ESTIMATES_NOT_ASSET_CHANGE',
        frozen_manifest_sha256=FROZEN_MANIFEST_SHA,frozen_identity=FROZEN_IDENTITY,
        reason='Shared codec combines rounded predictor products; pinned target DecodeBlock shifts each product separately without +32',
        shared_codec_or_frozen_outputs_modified=False,phrases=rows,
        limits=['Raw zero-alignment waveform metrics, not phase/gain fitting or quality acceptance','Gaussian scalar noADSR/gain, declared key-on delay and counter prime; not full guest SPU execution'])
    report['identity_sha256']=sha(canonical(report));(output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def generate(output):
    output=Path(output).resolve()
    require(P.resolve() in output.parents and not output.exists(),'fresh private rate1760 output directory required')
    before=snapshot_frozen();frozen,plan,raws,bank=authenticated_inputs();h=kernel();filt=filter_metadata(h)
    output.mkdir(parents=True);exe,oracle=spu.build_oracle(output/'spu-oracle-private')
    rows=[];total=0
    for name,route,raw in zip('ABC',plan['routes'],raws):
        stored=resample_raw(raw,h)
        require(len(stored)==route['stored_frames'],'route/stored extent mismatch')
        encoded,encoding=old.encode_oneshot([int(x)for x in stored],route['proposed_adpcm_bytes'])
        require(len(encoded)==route['proposed_adpcm_bytes'],'ADPCM allocation extent')
        fullframes=len(encoded)//16*28
        exact=spu.decode_oneshot(encoded,fullframes)
        differential=spu.compare_decoder(exe,output/'spu-oracle-private',name,encoded,exact)
        model=old.decode_playback(encoded,fullframes)
        require(exact[encoding['padded_frames']:]==[0]*28,'exact terminal silence')
        base='phrase-'+name;files={}
        save_file(output,base+'.adpcm',encoded,files)
        save_file(output,base+'-stored-rate1760.pcm16le',old.pcm_bytes(stored),files)
        save_file(output,base+'-pinned-decoded-rate1760.pcm16le',old.pcm_bytes(exact),files)
        save_file(output,base+'-encoder-model-decoded-rate1760.pcm16le',old.pcm_bytes(model),files)
        # Stored-rate PCM is a rational18949.21875Hz, not an integer WAV clock.
        # The native44100-rate Gaussian output is the reproducible WAV witness.
        gaussian_metrics,gaussmeta=gaussian_file(output,base,exact,raw,PITCH,files)
        reconstruction=resample_poly(np.asarray(exact[:len(stored)],dtype=float),128,55,window=h,padtype='constant')[:len(raw)]
        save_file(output,base+'-bandlimited-reconstruction-44100.f64le',np.asarray(reconstruction,dtype='<f8').tobytes(),files)
        data_duration=Fraction(encoding['padded_frames'],1)/RATIO
        require(data_duration>=route['gate_frames_nominal']+65474 and data_duration>=route['gate_frames_nominal']+NATIVE_RELEASE,'full source/native release storage coverage')
        row=dict(name=name,route=route,source_frames=len(raw),stored_frames=len(stored),native_pitch=PITCH,
            encoding=encoding,adpcm_bytes=len(encoded),target_decoder_differential=differential,
            encoder_model_decoded_vs_filtered=old.metrics(stored,model[:len(stored)]),
            pinned_target_decoded_vs_filtered=old.metrics(stored,exact[:len(stored)]),
            encoder_model_vs_pinned_decoder=old.metrics(model,exact),
            pinned_gaussian_vs_source=gaussian_metrics,gaussian=gaussmeta,
            bandlimited_reconstruction_vs_source=old.metrics(raw,reconstruction),
            native_tail_timing=dict(source_release_frames=65474,pinned_native_model_release_ticks=NATIVE_RELEASE,
                source_minus_native_release_nominal_frames=65474-NATIVE_RELEASE,
                padded_data_duration_native_frames=[data_duration.numerator,data_duration.denominator],
                padded_data_surplus_after_gate_plus_native_release_frames=float(data_duration-route['gate_frames_nominal']-NATIVE_RELEASE),
                caveat='Nominal arithmetic only; not a bound on late KOFF, pause, drift, key-on skew or ownership lifetime'),files=files)
        rows.append(row);total+=len(encoded)
        print(json.dumps(dict(phrase=name,stored_frames=len(stored),adpcm_bytes=len(encoded),pinned_decode_mismatches=0)),flush=True)
    require([r['adpcm_bytes']for r in rows]==[64112,40656,42608] and total+len(bank)==242464,'expected three-phrase bank geometry')
    corrected=correct2048(output/'corrected-frozen2048',frozen,raws,exe)
    require(snapshot_frozen()==before,'frozen2048 evidence changed during read-only rate1760 generation')
    deps={str(p.relative_to(old.ROOT)):sha(p.read_bytes())for p in (P/'generate1760.py',P/'pinned_spu1760.py',P/'route1760.py')}
    report=dict(policy=POLICY,status='PRIVATE_RATE1760_CHOSEN_PHASE_FULL_TAIL_DIAGNOSTIC_NOT_RUNTIME_OR_AUDIO_ACCEPTANCE',
        record=14,native_pitch=PITCH,resample_ratio=[55,128],stored_rate=[2425500,128],
        frozen_source_manifest_sha256=FROZEN_MANIFEST_SHA,frozen_source_identity=FROZEN_IDENTITY,
        explicit_phase=frozen['explicit_phase'],source_oracle_reused_without_regeneration=True,
        source_raw_frames_reused=sum(len(x)for x in raws),dependencies_sha256=deps,
        filter=filt,numpy_version=np.__version__,scipy_version=scipy.__version__,pinned_target_oracle=oracle,
        phrases=rows,appended_adpcm_bytes=total,total_with_old_bank_bytes=total+len(bank),
        retained_old_bank=frozen['retained_old_bank'],frozen2048_before_after_sha256=before,
        frozen2048_unchanged=True,corrected2048_report_identity=corrected['identity_sha256'],
        corrected2048_report_sha256=sha((output/'corrected-frozen2048/report.json').read_bytes()),
        limits=['Exact resampling ratio55/128 is distinct from source metadata representation ratio110/181',
            'Reused chosen phase/nominal source trajectories include full65474source release tail and all post-KOFF bends; not free-running physical source phase',
            'Existing encoder model remains unchanged; exact target decoder and its separate errors are newly checked against pinned DecodeBlock',
            'No ADSR/TL/velocity/pan/master/ALFO/DSP or empirical gain/phase fitting baked; native gain/envelope applied once separately',
            'Lower bandwidth and integer ADPCM/Gaussian interpolation remain lossy diagnostic differences',
            '242464bytes is a size, not actual SE/reverb/free-list/allocation proof; no media/GUI/runtime/prod/default change',
            '22264native release and43210nominal surplus are conditional arithmetic, not permission to ignore late KOFF/pause/drift/steals/close'])
    report['identity_sha256']=sha(canonical(report));(output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();m=generate(args.output);print(json.dumps(dict(identity_sha256=m['identity_sha256'],bank_bytes=m['total_with_old_bank_bytes'],native_pitch=m['native_pitch'])))
