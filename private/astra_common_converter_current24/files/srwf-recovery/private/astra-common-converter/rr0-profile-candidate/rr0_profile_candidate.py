"""Opt-in record9 RR0 profile + lowered-stream bundle. Never an RR0 keyfit-only API.
No default force-release policy and no physical timing/quality acceptance.
"""
from pathlib import Path
import copy,hashlib,json,sys
P=Path(__file__).resolve().parent;ROOT=P.parents[3];LOWER=P.parent/'rr0-gate-lowering'
sys.path[:0]=[str(LOWER),str(ROOT/'srwf-code-recovery/tools')]
from rr0_gate_lowering import compile_gates,TargetContract
from layer_note_stream import pack
from ss_control_analysis import decode_layer
from ss_analysis_tones import inspect
from ss_envelope_plan import source_pitch_register,fit,spu_time
from ss_native_timing_fit import native_phase_seconds
from ss_reference_envelope import key_scale
from source_tempo_state import increment

FORCE_STOP_FASTEST_LINEAR_SHIFT0='force-stop-fastest-linear-shift0-v1-candidate'
LOWERING_MANIFEST_SHA='2014e82cf789ce791486023e21456d68b500d53c8c815f4557a7eb1bcabf3de7'
DRIVER_SHA='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
TONE9_SHA='025b4442933c45fe4a6157e16fee3e3d58e0c1682ee12a9d449fbc1dcf774355'
ENV_FIELDS=('attack','hold','decay1','decay2','release','decay_level','key_rate_scale','loop_start_link')
# source_region: key, region offset, source PCM frames, unity, PS pitch, total
# decoded target frames incl. terminal, source SCSP pitch. Identity guard only;
# these are not magic durations or an extension to arbitrary RR0 instruments.
KNOWN={0:(36,88,4415,48,2048,4452,0x7800),9:(60,392,3747,84,1024,3780,0x7000)}
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(value):return json.dumps(json.loads(json.dumps(value)),sort_keys=True,separators=(',',':')).encode()
def digest(value):return sha(canonical(value))
def equal(a,b):return canonical(a)==canonical(b)
def phases(p):return [x for x in (p['first'],p['loop'])if x is not None]
def check_lowering_source():
    manifest=(LOWER/'SOURCE_MANIFEST.json').read_bytes()
    if sha(manifest)!=LOWERING_MANIFEST_SHA:raise ValueError('frozen lowering manifest changed')
    # Only compiler source is required at runtime; full stage isolation is tested
    # separately. Loading a modified same-named helper must never mint a bundle.
    row=next(x for x in json.loads(manifest)['files']if x['path']=='rr0_gate_lowering.py')
    if sha((LOWER/row['path']).read_bytes())!=row['sha256']:raise ValueError('frozen lowering compiler changed')

def _fingerprints(profile,pair,plans):
    out={'profile':digest(profile),'lowered_plans':digest(plans),'stream_profile':digest(pair['profile'])}
    for name in ('first','steady'):
        if pair[name] is None:continue
        out[name+'_sfsc']=sha(pair[name]);out[name+'_groups']=sha(pair[name+'_groups']);out[name+'_silent']=digest(pair[name+'_silent'])
    return out

def verify_candidate_bundle(bundle):
    """Call again immediately before staging/writing; reject stale mixed artifacts."""
    c=bundle['certificate']
    if c.get('certificate_digest')!=digest({k:v for k,v in c.items()if k!='certificate_digest'}):raise ValueError('candidate certificate metadata changed')
    if c.get('status')!='CONDITIONAL_RR0_GATE_LOWERED_PROFILE_NOT_GAME_READY' or c.get('record')!=9 or c.get('force_release_policy')!=FORCE_STOP_FASTEST_LINEAR_SHIFT0:raise ValueError('not an explicit RR0 candidate bundle')
    if c.get('physical_timing_accepted')is not False or c.get('audio_accepted')is not False:raise ValueError('candidate certificate promoted without physical/audio evidence')
    TargetContract(**c['target_contract']).validate()
    if _fingerprints(bundle['profile'],bundle['streams'],bundle['lowered_plans'])!=c['artifact_fingerprints']:raise ValueError('profile/streams/plan bundle mismatch')
    return True

def build_candidate_profile(profile_builder, *, candidate_mode, record, tone, bank, driver,
        original_plans, lowered_plans, lowering_certificate, region_certificates,
        samples, adpcm, pitches, header, tempo_segments,
        force_release_policy, envelope_fallback, **profile_options):
    """No I/O beyond frozen source verification. Return profile+streams+certificate.

    profile_builder is common_pipeline.profile. region_certificates are the exact
    explicit certificates passed to the frozen compiler. header is pack()'s
    program_count/ppqn/loop_start_tick/end_tick. tempo_segments=[(ticks,tempo)].
    Non-RR0 envelopes go unchanged through the explicitly supplied fallback.
    """
    if candidate_mode!='conditional-candidate' or record!=9:raise ValueError('RR0 helper is not exact mode or another record')
    if force_release_policy!=FORCE_STOP_FASTEST_LINEAR_SHIFT0:raise ValueError('explicit supported force-release candidate policy required')
    if not callable(profile_builder)or not callable(envelope_fallback):raise ValueError('explicit profile/fallback functions required')
    if 'envelope'in profile_options:raise ValueError('cannot bypass certificate envelope guard')
    check_lowering_source()
    if sha(driver)!=DRIVER_SHA or sha(tone)!=TONE9_SHA:raise ValueError('known source revision/tone mismatch')
    if not equal(bank,inspect(tone)):raise ValueError('bank is not the verified original tone parse')
    if header['program_count']!=len(bank['instruments']):raise ValueError('program count')
    if not tempo_segments:raise ValueError('explicit source tempo segments required')
    max_increment=max(increment(tempo,header['ppqn'])for _,tempo in tempo_segments)
    if not isinstance(lowering_certificate,dict):raise ValueError('compiled lowering certificate required')
    if lowering_certificate.get('status')!='CONDITIONAL_COMPILER_CANDIDATE_NOT_PHYSICAL_TIME_OR_AUDIO_ACCEPTANCE':raise ValueError('compiled lowering certificate required')
    contract=TargetContract(**lowering_certificate['contract']);contract.validate()
    if(contract.updates_numerator,contract.updates_denominator)!=(44100,5280):raise ValueError('target batching differs from the checked C clock')
    certs={int(k):copy.deepcopy(v)for k,v in region_certificates.items()}
    expected_plan,expected_proof=compile_gates(original_plans,certs,loop_start_tick=header['loop_start_tick'],end_tick=header['end_tick'],max_increment=max_increment,contract=contract)
    if not equal(lowered_plans,expected_plan)or not equal(lowering_certificate,expected_proof):raise ValueError('lowered plan or certificate does not replay exactly')
    regions=original_plans['first']['regions'];used={(n['region_id'],n['key'])for p in phases(original_plans)for n in p['notes']}
    allowed={};identities=[];seen_sources=set();rr_used=set()
    for rid,key in sorted(used):
        r=regions[rid];d=decode_layer(tone[r['region_offset']:r['region_offset']+32]);env=d['envelope']
        if env['release']!=0:continue
        rr_used.add(rid);source_rid=r.get('source_region_id',rid)
        if source_rid not in KNOWN or source_rid in seen_sources:raise ValueError('RR0 outside the two known used identities')
        k,off,frames,unity,pitch,total,source_pitch=KNOWN[source_rid]
        if(key,r['region_offset'],r['pcm_frames'],r['unity_key'],pitches.get((rid,key)))!=(k,off,frames,unity,pitch):raise ValueError('known RR0 region/key/pitch identity differs')
        c=certs.get(rid);s=samples[r['sample_id']]
        if c is None or c['decoded_frames']!=total or c['pitch']!=pitch or not equal(c['envelope'],env):raise ValueError('eligibility certificate contradicts source')
        ins=bank['instruments'][r['source_program']]
        for name,actual in [('hardware_pitch_lfo_depth',d['hardware_lfo']['pitch_depth_code']),('hardware_amp_lfo_depth',d['hardware_lfo']['amp_depth_code']),('software_peg',int(d['driver_flags']['software_peg_enabled'])),('software_plfo',int(d['driver_flags']['software_plfo_enabled'])),('portamento',ins['portamento'])]:
            if c[name]!=actual:raise ValueError('eligibility modulation certificate differs')
        if s['source_geometry']!=original_plans['first']['samples'][r['sample_id']]['source_geometry']:raise ValueError('sample geometry/identity differs')
        lo=s['bank_offset'];encoded=adpcm[lo:lo+s['adpcm_size']]
        if sha(encoded)!=s['sha256'] or len(encoded)//16*28!=total or len(encoded)%16 or encoded[-16:]!=bytes([0,1])+bytes(14) or any(encoded[i+1]for i in range(0,len(encoded)-16,16)):raise ValueError('actual one-shot terminal sample differs')
        actual_source_pitch=source_pitch_register(driver,key,r['unity_key'],round(r['fine_tune_cents']*256/100),0)
        if actual_source_pitch!=source_pitch or key_scale(actual_source_pitch,env['key_rate_scale'])!=0:raise ValueError('AR31 scale0 proof differs')
        signature=(tuple(env[n]for n in ENV_FIELDS),actual_source_pitch)
        if signature in allowed:raise ValueError('ambiguous envelope-only dispatch')
        allowed[signature]=(rid,key);seen_sources.add(source_rid)
        identities.append(dict(region=rid,source_region=source_rid,key=key,source_pitch=actual_source_pitch,target_pitch=pitch,sample_sha256=s['sha256']))
    if seen_sources!=set(KNOWN)or rr_used!=set(certs):raise ValueError('all and only the known used RR0 identities must be certified')
    attack=fit(native_phase_seconds(31,0,True),'attack');sustain=fit(None,'sustain')
    adsr1=(int(attack['exponential'])<<15)|(attack['shift']<<10)|(attack['step']<<8)|0xff
    adsr2=(1<<14)|(sustain['shift']<<8)|(sustain['step']<<6) # linear release shift0
    if(adsr1,adsr2)!=(0x0cff,0x5fc0):raise ValueError('checked ADSR construction changed')
    seen=[]
    def envelope(env,source_pitch):
        if env['release']!=0:return envelope_fallback(env,source_pitch)
        signature=(tuple(env[n]for n in ENV_FIELDS),source_pitch)
        if signature not in allowed:raise ValueError('uncertified RR0 keyfit request')
        rid,key=allowed[signature];seen.append((rid,key))
        times=dict(attack_complete_s=18/44100,decay_minus20db_s=None,release_minus60db_s=None,
                   release_target_meaning='source RR0 is held; no finite release timing target')
        result=dict(status='CANDIDATE_NOT_QUALITY_APPROVED',semantic_lowering='RR0_PLATEAU_ONESHOT_CERTIFIED_GATE_DELAY',adsr1=adsr1,adsr2=adsr2,
                    attack=copy.deepcopy(attack),sustain=copy.deepcopy(sustain),
                    decay_transition_max_delay_s=16/44100,decay_transition_max_amplitude_drop=8/32768,
                    release=dict(shift=0,step=0,exponential=False,policy=force_release_policy,target_s=None,
                        actual_s=spu_time(0,0,True,False,120),error_s=None,error_percent=None,
                        meaning='host-model force-stop candidate only; not a source RR0 fit'),
                    natural_gate_release='only after conditionally certified sample-silent bound',
                    physical_timing_accepted=False,audio_accepted=False)
        return times,result
    # Profile and streams are built together from the identical certified plan.
    pair=pack(lowered_plans,pitches,**header)
    profile=profile_builder(record,tone,bank,driver,lowered_plans,envelope=envelope,**profile_options)
    if sorted(seen)!=sorted(allowed.values()):raise ValueError('profile did not consume each certified RR0 key exactly once')
    for identity in identities:
        matches=[k for k in profile['keyfits']if(k['region'],k['key'])==(identity['region'],identity['key'])]
        if len(matches)!=1 or(matches[0]['fit']['adsr1'],matches[0]['fit']['adsr2'])!=(adsr1,adsr2):raise ValueError('profile lost certified RR0 fields')
    profile['c']+='\n/* CONDITIONAL RR0 gate-lowered candidate: finite linear RR shift0 is force-stop policy only; not source RR0 fitting. */\n'
    certificate=dict(status='CONDITIONAL_RR0_GATE_LOWERED_PROFILE_NOT_GAME_READY',record=9,
        force_release_policy=force_release_policy,target_contract=copy.deepcopy(lowering_certificate['contract']),
        lowering_certificate_sha256=digest(lowering_certificate),original_plans_sha256=digest(original_plans),
        frozen_lowering_manifest_sha256=LOWERING_MANIFEST_SHA,identities=identities,
        adsr1=adsr1,adsr2=adsr2,physical_timing_accepted=False,audio_accepted=False,
        force_release_host_model_samples=2,force_release_hardware_verified=False,
        limits=['Declared P/H/extra are not measured physical timing guarantees.','Source attack18 vs target19 samples and small native decay transition differ; not bit-exact source envelope.','No RR31 infinite-release substitution; source RR0 target is not fitted to finite RR.','Fastest linear release can click on forced interruption; no auditory acceptance.','Native allocator/SE coexistence and actual Close/transition behavior are not established by profile creation.'])
    certificate['artifact_fingerprints']=_fingerprints(profile,pair,lowered_plans)
    certificate['certificate_digest']=digest(certificate) # consistency seal, not an external signature
    bundle=dict(profile=profile,streams=pair,lowered_plans=copy.deepcopy(lowered_plans),certificate=certificate)
    verify_candidate_bundle(bundle);return bundle
