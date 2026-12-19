"""Finite compile-transform regression; no profile acceptance or media creation."""
from pathlib import Path
import copy,hashlib,json,struct,sys
from high_pitch import ROOT
from integrate_candidate import apply_candidate
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from ss_convert_layers import convert_bank
from spu_loop_resample import corrected_pitch
from layer_note_stream import pack
from layer_score import decode
from layer_vab import build
from ss_control_analysis import decode_layer
from ss_envelope_plan import source_pitch_register
from ss_native_timing_fit import native_timing_plan
HERE=Path(__file__).resolve().parent
sha=lambda d:hashlib.sha256(d).hexdigest()

def main():
    raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    t,s,e,_=struct.unpack_from('>4I',raw,7*16);tone=raw[t:s];bank=inspect(tone);base=s+struct.unpack_from('>I',raw,s+2)[0];ppqn,nt,normal,loopoff=struct.unpack_from('>4H',raw,base);seq=parse_stream(raw,base+normal,e)
    plans=unify(plan_loop_carry(seq,bank));_,samples,adpcm=convert_bank(bank,tone,400000)
    snapshot=copy.deepcopy((plans,samples));original_hash=sha(adpcm)
    new,ns,nb,pitches,report=apply_candidate(plans,samples,adpcm,tone,driver,raw)
    assert (plans,samples)==snapshot and sha(adpcm)==original_hash
    newrid=report['new_region_id'];newsid=report['new_sample_id'];allpitches={};oldpitches={};low_checks=0
    for before,after in zip((plans['first'],plans['loop']),(new['first'],new['loop'])):
        for a,b in zip(before['notes'],after['notes']):
            r=after['regions'][b['region_id']];ident=(b['region_id'],b['key'])
            if ident in pitches:
                value=pitches[ident];assert a['region_id']==13 and a['key']==100
            else:
                value=corrected_pitch(ns[b['sample_id']]['resample_plan'],b['key'],r['unity_key'],r['fine_tune_cents'])['register']
                oldr=before['regions'][a['region_id']]
                oldvalue=corrected_pitch(samples[a['sample_id']]['resample_plan'],a['key'],oldr['unity_key'],oldr['fine_tune_cents'])['register']
                assert value==oldvalue and a==b;low_checks+=1
            allpitches[ident]=value;oldpitches[(a['region_id'],a['key'])]=value
    # Old-plan high-note pitch4096 is a structure-only comparator, not a valid
    # playable conversion. This comparator tests event/group/control invariance.
    oldpack=pack(plans,oldpitches,program_count=bank['instrument_count'],ppqn=ppqn,loop_start_tick=seq.get('loop_start_tick'),end_tick=seq['end_tick'])
    newpack=pack(new,allpitches,program_count=bank['instrument_count'],ppqn=ppqn,loop_start_tick=seq.get('loop_start_tick'),end_tick=seq['end_tick'])
    changed=0;events=0;groups={}
    for phase in ('first','steady'):
        assert oldpack[phase+'_groups']==newpack[phase+'_groups'] and oldpack[phase+'_silent']==newpack[phase+'_silent']
        a=decode(oldpack[phase],profile=oldpack['profile'])[1];b=decode(newpack[phase],profile=newpack['profile'])[1]
        assert len(a)==len(b)
        for x,y in zip(a,b):
            # Compare all packed fields except the explicitly changed sample/rid.
            if x!=y:
                changed+=1;assert x.get('region')==13 or x.get('region_id')==13,(x,y)
                restored=dict(y)
                for key in ('region','region_id'):
                    if key in restored:assert restored[key]==newrid;restored[key]=13
                for key in ('sample','sample_id'):
                    if key in restored:assert restored[key]==newsid;restored[key]=13
                assert restored==x,(x,y)
        events+=len(a);groups[phase]=len(newpack[phase+'_groups'])
    assert changed==4
    # Validate complete native key -> tone -> sample selection independently of
    # the provisional timing fitter. Explicit zero ADSR is syntax-only staging.
    region_adsr={i:(0,0)for i in range(len(new['first']['regions']))}
    vh,vab=build(new['first'],ns,nb,region_adsr,priority=0)
    matched=0
    for plan in (new['first'],new['loop']):
        for note in plan['notes']:
            p=note['native_program'];count=vh[32+16*p];at=32+2048+512*p
            choices=[vh[at+32*j:at+32*(j+1)]for j in range(count)if vh[at+32*j+6]<=note['key']<=vh[at+32*j+7]]
            assert len(choices)==1
            assert struct.unpack_from('<2H',choices[0],20)==(p,note['sample_id']+1)
            matched+=1
    # Per-key source envelope identity stays tied to original key/unity/fine.
    source_region=plans['first']['regions'][13];derived_region=new['first']['regions'][newrid];env=decode_layer(tone[544:576])['envelope']
    fits=[]
    for key in sorted({n['key']for p in(plans['first'],plans['loop'])for n in p['notes']if n['region_id']==13}):
        a=source_pitch_register(driver,key,source_region['unity_key'],round(source_region['fine_tune_cents']*256/100),0)
        b=source_pitch_register(driver,key,derived_region['unity_key'],round(derived_region['fine_tune_cents']*256/100),0)
        assert a==b and native_timing_plan(env,a)==native_timing_plan(env,b)
        fits.append(key)
    # Generic invocation on representative original Mio input must be identity.
    mt,ms=struct.unpack_from('>2I',raw,31*16)
    noop=apply_candidate(plans,samples,adpcm,raw[mt:ms],driver,raw)
    assert noop[0]is plans and noop[1]is samples and noop[2]is adpcm and not noop[3] and not noop[4]['applied']
    try:apply_candidate(new,ns,nb,tone,driver,raw)
    except ValueError: pass
    else:raise AssertionError('must reject double application')
    report.update(status='PASS: candidate compile transform only',unmodified_note_pitch_comparisons=low_checks,packed_event_comparisons=events,packed_changed_events=changed,group_bytes=groups,groups_and_silent_lists_exact=True,vab_exact_key_to_sample_checks=matched,source_keyfit_identity_keys=fits,mio_nonmatching_tone_noop=True,double_application_refused=True,vab_test_adsr='Explicit zero syntax-only, not playable ADSR',structural_baseline_highpitch='4096 surrogate used only to compare stream fields; not original playable conversion')
    (HERE/'integration-result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
