"""Opt-in post-sample compile transform for the verified record7/key100 candidate.

Pure local plan transformation. Does not write files, media or a runtime default.
Other immutable source tones are returned unchanged, with no pitch overrides.
"""
import copy,hashlib,json
from high_pitch import make_record7_tone_candidate,TONE_SHA,BGM_SHA,DRIVER_SHA

def sha(data):return hashlib.sha256(data).hexdigest()
def fingerprint(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())

def apply_candidate(plans,samples,adpcm,tone,driver,raw=None,*,max_bank_bytes=400000):
    """Return (plans,samples,adpcm,pitch_overrides,report).

    Only a matched source tone is transformed. New sample is appended, not used
    to replace an old one. `pitch_overrides[(new_region_id, 100)] == 4096` MUST be
    consumed before generic sample-ratio pitch calculation; the derived sample
    deliberately has no ratio fields, so silently ignoring it cannot succeed.
    Source unity/fine/envelope metadata are copied unchanged for keyfit creation.
    """
    if raw is not None and sha(raw)!=BGM_SHA:raise ValueError('source archive revision')
    if sha(driver)!=DRIVER_SHA:raise ValueError('source driver revision')
    if sha(tone)!=TONE_SHA:
        return plans,samples,adpcm,{},dict(applied=False,reason='not_the_verified_record7_tone',input_objects_preserved=True)
    before_plan=fingerprint(plans);before_samples=fingerprint(samples);before_audio=sha(adpcm)
    first=plans['first'];loop=plans.get('loop');traversals=[first]+([]if loop is None else[loop])
    if loop is None:raise ValueError('record7 expected steady traversal')
    original_rid=13;original_sid=13;r=first['regions'][original_rid]
    if (r['region_id'],r['sample_id'],r['source_program'],r['key_low'],r['key_high'],r['region_offset'],r['unity_key'],r['fine_tune_cents'])!=(13,13,10,0,127,544,72,0.0):
        raise ValueError('record7 region binding mismatch or already transformed')
    if any(p['regions']!=first['regions']or p['samples']!=first['samples']or p['native_programs']!=first['native_programs'] for p in traversals):
        raise ValueError('requires shared first/steady compile tables')
    if [s['sample_id']for s in samples]!=list(range(len(samples)))or len(first['samples'])!=len(samples):
        raise ValueError('sample IDs/count mismatch')
    if [x['region_id']for x in first['regions']]!=list(range(len(first['regions']))):raise ValueError('region IDs')
    if samples[original_sid]['source_geometry']!=[151832,8,7359,0,'off']:raise ValueError('sample source geometry')
    end=0
    for i,s in enumerate(samples):
        size=s['adpcm_size']
        if s['bank_offset']!=end or size<=0 or size%16 or sha(adpcm[end:end+size])!=s['sha256']:raise ValueError('input sample bank integrity')
        if first['samples'][i]['source_geometry']!=s['source_geometry']:raise ValueError('sample/plan geometry')
        end+=size
    if end!=len(adpcm):raise ValueError('input bank trailing bytes')
    eligible=[[(i,n)for i,n in enumerate(p['notes'])if n['region_id']==original_rid and n['key']==100]for p in traversals]
    if len(eligible[0])!=4 or eligible[1]:raise ValueError('expected four first-only high notes')
    old_note_counts=[]
    for phase,p,selected in zip(('first','steady'),traversals,eligible):
        low=[n for n in p['notes']if n['region_id']==original_rid and n['key']!=100]
        if len(low)!=(36 if phase=='first'else 12) or any(n['key']>=100 for n in low):raise ValueError('unreviewed source keys')
        if any(n['sample_id']!=original_sid or n['program']!=10 or n['lane']!=r['lane'] for n in low):raise ValueError('source note binding')
        for _,n in selected:
            if n['channel']!=10 or n['program']!=10 or n['sample_id']!=original_sid or n['lane']!=r['lane']:raise ValueError('high-note binding')
        if any(e['type']=='bend'and e.get('channel')==10 for e in p['controls_and_flow']):raise ValueError('candidate does not implement pitch bend')
        old_note_counts.append(len(low))
    newdata,meta,_=make_record7_tone_candidate(tone,driver,max_bank_bytes)
    if len(adpcm)+len(newdata)>max_bank_bytes:raise ValueError('aggregate diagnostic bank budget exceeded')
    newrid=len(first['regions']);newsid=len(samples)
    if newsid>=255:raise ValueError('VAB sample capacity')
    region=copy.deepcopy(r);region.update(region_id=newrid,sample_id=newsid,key_low=100,key_high=100)
    plan_sample=dict(sample_id=newsid,source_geometry=copy.deepcopy(samples[original_sid]['source_geometry']),variant='scsp_output_prerender',source_key=100,source_pitch_register=meta['source_pitch_register'])
    result=copy.deepcopy(plans)
    for p in (result['first'],result['loop']):
        p['regions'][original_rid]['key_high']=99;p['regions'].append(copy.deepcopy(region));p['samples'].append(copy.deepcopy(plan_sample))
        for program in p['native_programs']:
            if original_rid in program['region_ids']:
                if len(program['region_ids'])>=16:raise ValueError('native tone capacity after split')
                program['region_ids'].append(newrid)
        for n in p['notes']:
            if n['region_id']==original_rid and n['key']==100:n.update(region_id=newrid,sample_id=newsid)
    output_samples=copy.deepcopy(samples)
    output_samples.append(dict(sample_id=newsid,bank_offset=len(adpcm),adpcm_size=len(newdata),loop_relative_byte_offset=meta['loop_relative_byte_offset'],source_geometry=copy.deepcopy(samples[original_sid]['source_geometry']),
      resample_plan=dict(kind='fixed_source_scsp_output',requires_explicit_pitch_override=True,fixed_source_key=100,source_pitch_register=meta['source_pitch_register'],fixed_spu_pitch_register=4096,rendered_frames=meta['rendered_frames']),
      encoding_plan=meta['encoding_plan'],sha256=sha(newdata),decoded_rmse_vs_resampled_pcm=meta['adpcm_pre_interpolation_error']['rmse'],decoded_peak_error_vs_resampled_pcm=meta['adpcm_pre_interpolation_error']['peak'],decoder_loop_repeat_verified=False,
      source_render_candidate=meta))
    output=bytes(adpcm)+newdata;overrides={(newrid,100):4096}
    # Exact invariants: only the identified notes' region/sample fields can change.
    for old,new in zip(traversals,(result['first'],result['loop'])):
        if len(old['notes'])!=len(new['notes']):raise AssertionError('note count changed')
        for a,b in zip(old['notes'],new['notes']):
            expected=copy.deepcopy(a)
            if a['region_id']==original_rid and a['key']==100:expected.update(region_id=newrid,sample_id=newsid)
            if expected!=b:raise AssertionError('unrelated note content changed')
        for field in old:
            if field not in ('notes','regions','samples','native_programs')and old[field]!=new[field]:raise AssertionError('non-note plan field changed: '+field)
    if output[:len(adpcm)]!=adpcm or output_samples[:-1]!=samples:raise AssertionError('existing samples changed')
    if fingerprint(plans)!=before_plan or fingerprint(samples)!=before_samples or sha(adpcm)!=before_audio:raise AssertionError('input object mutated')
    report=dict(applied=True,status='candidate_compile_transform_not_audio_acceptance',record=7,source_region_id=original_rid,new_region_id=newrid,source_sample_id=original_sid,new_sample_id=newsid,
      remapped_first_notes=4,remapped_steady_notes=0,unchanged_other_region_notes=dict(first=36,steady=12),input_note_event_counts=[len(p['notes'])for p in traversals],
      existing_samples=len(samples),added_adpcm_bytes=len(newdata),bank_bytes=len(output),original_bank_prefix_sha256=before_audio,original_bank_prefix_preserved=True,old_samples_metadata_exact=True,
      non_remapped_note_dicts_exact=True,controls_flow_and_silent_notes_exact=True,source_unity_fine_envelope_unchanged=True,
      pitch_overrides=[dict(region=newrid,key=100,register=4096)],source_geometry_kept_for_provenance=True,
      limits=['Candidate only. The source waveform path is validated; PS Gaussian/EG/audio acceptance remains separate.','Original region is restricted to 0..99 only because all current first/steady noncandidate keys are below100; other future keys must be re-audited.','New sample requires explicit fixed pitch override, not generic mathematical pitch compensation.'])
    return result,output_samples,output,overrides,report
