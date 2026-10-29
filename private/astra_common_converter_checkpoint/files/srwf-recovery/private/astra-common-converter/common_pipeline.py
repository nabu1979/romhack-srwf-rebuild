"""Shared F catalogue compiler, isolated from accepted media and legacy tooling.

No per-record source rewriting. The caller chooses legacy or explicit candidate
feature engines. A successful asset build is NOT a game/audio acceptance.
"""
from pathlib import Path
import copy, hashlib, json, math, struct, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'srwf-code-recovery/tools'))
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from ss_convert_layers import convert_bank
from layer_note_stream import pack
from layer_score import decode
from layer_vab import build as build_vab
from spu_loop_resample import corrected_pitch
from ss_control_analysis import decode_layer, driver_v220_velocity as legacy_velocity
from ss_envelope_plan import source_pitch_register
from ss_native_timing_fit import native_timing_plan as legacy_envelope
from audit_layer_profile_coverage import reasons as legacy_reasons

BGM_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
DRIVER_SHA = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
sha = lambda data: hashlib.sha256(data).hexdigest()

def phases(plans):
    return [p for p in (plans['first'], plans['loop']) if p is not None]

def parse_record(raw, driver, record):
    if sha(raw) != BGM_SHA or sha(driver) != DRIVER_SHA:
        raise ValueError('source revision differs')
    if type(record) is not int or not 0 <= record < 65:
        raise ValueError('F registration index')
    t, s, e, end = struct.unpack_from('>4I', raw, record * 16)
    tone = raw[t:s]
    bank = inspect(tone)
    count, pointer = struct.unpack_from('>HI', raw, s)
    if count != 1: raise ValueError('single-song bank required')
    base = s + pointer
    ppqn, nt, normal, loop = struct.unpack_from('>4H', raw, base)
    if normal != 8 + 8 * nt or not 8 <= loop < normal:
        raise ValueError('sequence header')
    seq = parse_stream(raw, base + normal, e)
    plans = unify(plan_loop_carry(seq, bank))
    return dict(record=record, tone=tone, effects=raw[e:end], bank=bank, sequence=seq, plans=plans,
                ppqn=ppqn, tempo_loop_index=(loop-8)//8,
                tempos=list(struct.iter_unpack('>II', raw[base+8:base+normal])))

def reachable(plans):
    """Drop definitions never selected by either first or steady traversal.

    Source identities remain explicit. Notes, controllers, silent timers and
    layer-group boundaries are unchanged. Shared PCM is not pruned/reencoded.
    This is compile-time dead-definition elimination, not voice dropping.
    """
    result = copy.deepcopy(plans)
    used_regions = sorted({n['region_id'] for p in phases(plans) for n in p['notes']})
    used_programs = sorted({n['native_program'] for p in phases(plans) for n in p['notes']})
    rm = {old: new for new, old in enumerate(used_regions)}
    pm = {old: new for new, old in enumerate(used_programs)}
    for p in phases(result):
        regions = []
        for old in used_regions:
            r = copy.deepcopy(p['regions'][old])
            r['source_region_id'] = r.get('source_region_id', old)
            r['region_id'] = rm[old]
            regions.append(r)
        programs = []
        for old in used_programs:
            item = copy.deepcopy(p['native_programs'][old])
            item['source_native_program_id'] = old
            item['native_program'] = pm[old]
            item['region_ids'] = [rm[x] for x in item['region_ids'] if x in rm]
            if not item['region_ids']: raise AssertionError('empty reachable program')
            programs.append(item)
        p['regions'], p['native_programs'] = regions, programs
        for n in p['notes']:
            n['source_region_id'] = n['region_id']
            n['source_native_program_id'] = n['native_program']
            n['region_id'] = rm[n['region_id']]
            n['native_program'] = pm[n['native_program']]
    result['reachable_definition_map'] = dict(regions=used_regions, native_programs=used_programs)
    # All musical facts and grouping must remain identical after undoing remaps.
    for before, after in zip(phases(plans), phases(result)):
        assert len(before['notes']) == len(after['notes'])
        assert before['silent_notes'] == after['silent_notes']
        assert before['controls_and_flow'] == after['controls_and_flow']
        for a, b in zip(before['notes'], after['notes']):
            c = dict(b)
            c['region_id'] = c.pop('source_region_id')
            c['native_program'] = c.pop('source_native_program_id')
            assert a == c
    return result

def velocity_table(tone, index):
    base, end = struct.unpack_from('>2H', tone, 2)
    off = base + 10 * index
    if not base <= off or off + 10 > end: raise ValueError('velocity table bounds')
    return ([tone[off+k] for k in (0,3,6,9)],
            [tone[off+k] for k in (1,4,7)],
            [tone[off+k] for k in (2,5,8)])

def provably_disabled_lfo(plans, tone):
    """Conservative proof: gated at every onset and no CC1 bit6 ON on any
    channel using the region, anywhere in the first or steady score. Release
    carry is covered because the condition excludes ON commands globally.
    """
    on_channels = {e['channel'] for p in phases(plans) for e in p['controls_and_flow']
                   if e['type']=='controller' and e['controller']==1 and e['value']&64}
    result = {}
    for rid,r in enumerate(plans['first']['regions']):
        d=decode_layer(tone[r['region_offset']:r['region_offset']+32])
        l=d['hardware_lfo']
        if not (l['pitch_depth_code'] or l['amp_depth_code']): continue
        channels={n['channel'] for p in phases(plans) for n in p['notes'] if n['region_id']==rid}
        if channels and d['driver_flags']['hardware_lfo_modulation_wheel_gate'] and not channels&on_channels:
            result[rid]=dict(channels=sorted(channels), proof='new notes mask gated depths; no CC1 bit6 ON on any used channel in first or steady score',
                            includes_release_and_loop_carry=True)
    return result

def profile(record, tone, bank, driver, plans, *, velocity=legacy_velocity,
            envelope=legacy_envelope, allow_extended_lfo=False, eliminate_disabled_lfo=False):
    disabled = provably_disabled_lfo(plans,tone) if eliminate_disabled_lfo else {}
    regions = plans['first']['regions']
    rows, decoded, velindices = [], [], []
    diagnostics = []
    waves = {'sawtooth':0, 'square':1, 'triangle':2, 'noise':3}
    for rid, r in enumerate(regions):
        d = decode_layer(tone[r['region_offset']:r['region_offset']+32])
        decoded.append(d)
        ins = bank['instruments'][r['source_program']]
        bad = legacy_reasons(tone, bank, r)
        # Engine calls below validate both newly supported and existing inputs.
        bad = [x for x in bad if x not in ('velocity_curve_not_in_existing_decoder',
                                           'envelope_topology_not_in_existing_timing_fit')]
        l = dict(d['hardware_lfo'])
        if rid in disabled and 'lfo_not_in_existing_approximation' in bad:
            l['pitch_depth_code']=l['amp_depth_code']=0
            bad=[x for x in bad if x != 'lfo_not_in_existing_approximation']
        if allow_extended_lfo:
            bad = [x for x in bad if x != 'lfo_not_in_existing_approximation']
            if (l['pitch_depth_code'] or l['amp_depth_code']) and (
                    l['pitch_wave']=='noise' or l['amp_wave']=='noise'):
                bad.append('noise_requires_explicit_random_state')
        if bad: raise ValueError('region %d: %s' % (rid, ','.join(bad)))
        v = d['velocity_table_index']
        if v not in velindices: velindices.append(v)
        packed = (int(d['driver_flags']['hardware_lfo_modulation_wheel_gate']) |
                  waves[l['pitch_wave']]<<1 | waves[l['amp_wave']]<<3 |
                  l['amp_depth_code']<<5 | l['pitch_depth_code']<<8 | l['frequency_code']<<11)
        rows.append([r['source_program'], r['sample_id'], r['key_low'], r['key_high'],
                     d['total_level'], d['routing']['direct_pan'], d['routing']['direct_level'],
                     velindices.index(v), ins['volume_bias'], packed])
        if l['pitch_depth_code'] or l['amp_depth_code']:
            diagnostics.append(dict(region=rid, source_region=r.get('source_region_id',rid),
                                    lfo=l, source_free_running=not l['reset_on_key_on']))
    keys, fits = [], []
    for rid, key in sorted({(n['region_id'],n['key']) for p in phases(plans) for n in p['notes']}):
        r = regions[rid]
        pitch = source_pitch_register(driver, key, r['unity_key'], round(r['fine_tune_cents']*256/100), 0)
        times, fit = envelope(decoded[rid]['envelope'], pitch)
        keys.append([rid, key, fit['adsr1'], fit['adsr2']])
        fits.append(dict(region=rid, key=key, source_pitch=pitch, targets=times, fit=fit))
    velocity_rows = [[velocity(v, *velocity_table(tone, index)) for v in range(128)] for index in velindices]
    ranges = [i['pitchbend_range'] for i in bank['instruments']]
    bends = {}
    for code in ranges:
        if not 0 <= code <= 13: raise ValueError('bend range')
        span = 24 if code == 13 else code
        for v in range(128):
            word = (v-64)*4*span
            q = round(4096*2**(((v-64)*span/64)/12))
            assert word not in bends or bends[word] == q
            bends[word] = q
    mapping = [[-1]*16 for _ in regions]
    for p in plans['first']['native_programs']:
        for rid in p['region_ids']:
            assert mapping[rid][p['channel']] == -1
            mapping[rid][p['channel']] = p['native_program']
    for phase in phases(plans):
        for n in phase['notes']:
            assert mapping[n['region_id']][n['channel']] == n['native_program']
    def arr(typ,name,data):
        def fmt(v): return '{'+','.join(fmt(x) if isinstance(x,(list,tuple)) else str(x) for x in v)+'}'
        return 'static const '+typ+' '+name+' = '+fmt(data)+';\n'
    # Identical lexical format to frozen per-record generator: regression hashable.
    text = '#include "srwf_layer_profile.h"\n/* Private technical record'+str(record)+' data. Existing provisional timing approximation; not audio acceptance. */\n'
    if envelope is not legacy_envelope or allow_extended_lfo:
        text=text.replace('Existing provisional timing approximation','Explicit common-feature candidate; additional runtime integration required')
    text += arr('struct slp_region',f'regions[{len(rows)}]',rows)
    text += arr('struct slp_keyfit',f'keys[{len(keys)}]',keys)
    text += arr('struct slp_bend',f'bends[{len(bends)}]',sorted(bends.items()))
    text += arr('uint8_t',f'velocity[{len(velocity_rows)}][128]',velocity_rows)
    text += arr('uint8_t',f'ranges[{len(ranges)}]',ranges)
    text += f'const struct slp_profile record{record}_profile={{regions,keys,bends,velocity,ranges,{len(rows)},{len(keys)},{len(bends)},{len(velocity_rows)},{len(ranges)}}};\n'
    return dict(c=text, keyfits=fits, mapping=mapping, rows=rows, lfo_diagnostics=diagnostics,
                velocity_tables=velocity_rows, bends=sorted(bends.items()), ranges=ranges, disabled_lfo_proofs=disabled)

def stage_vab(plans, samples, adpcm, fits, tone, disabled_effect_inputs=None):
    region_adsr = {}
    for k in fits: region_adsr.setdefault(k['region'],(k['fit']['adsr1'],k['fit']['adsr2']))
    # Unused regions must be pruned explicitly, not assigned invented envelopes.
    needed = {rid for p in plans['first']['native_programs'] for rid in p['region_ids']}
    if not needed.issubset(region_adsr):
        raise ValueError('unreachable staged regions require explicit reachable-definition pass: '+str(sorted(needed-set(region_adsr))))
    wet = []; disabled_effects=[]
    for i,r in enumerate(plans['first']['regions']):
        d=decode_layer(tone[r['region_offset']:r['region_offset']+32])['routing']
        if d['effect_input_mix_level']:
            if disabled_effect_inputs and d['effect_input_select']in disabled_effect_inputs:
                disabled_effects.append(dict(region=i,**disabled_effect_inputs[d['effect_input_select']]))
                continue
            if d['effect_input_select']!=1: raise ValueError('unreviewed effect bus')
            wet.append(i)
    blob, report = build_vab(plans['first'], samples, adpcm, region_adsr, priority=0, reverb_regions=wet)
    checked=0
    for phase in phases(plans):
        for n in phase['notes']:
            p=n['native_program'];nt=blob[32+16*p];base=32+2048+512*p
            matching=[blob[base+32*j:base+32*(j+1)] for j in range(nt) if blob[base+32*j+6]<=n['key']<=blob[base+32*j+7]]
            assert len(matching)==1
            assert struct.unpack_from('<2H',matching[0],20)==(p,n['sample_id']+1)
            checked+=1
    report.update(staged_note_matches=checked, staged_vh_sha256=sha(blob), wet_regions=wet,
                  ready_for_audio=False, disabled_effect_send_proofs=disabled_effects,
                  region_adsr_basis='first fitted key staging only; selected-key native override before Flush required')
    return blob, report

def build_record(raw, driver, record, out, *, velocity=legacy_velocity,
                 envelope=legacy_envelope, allow_extended_lfo=False,
                 prune=False, eliminate_disabled_lfo=False, progress=None, sample_converter=convert_bank, post_sample_transform=None, prove_disabled_effect_inputs=None):
    """Build to a NEW directory, reporting every stage before executing it."""
    out=Path(out)
    if out.exists(): raise ValueError('new output directory required')
    out.mkdir(parents=True)
    def stage(name):
        if progress: progress(name)
    def js(name,value): (out/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    stage('parse_plan'); src=parse_record(raw,driver,record)
    original=src['plans']; plans=reachable(original) if prune else original
    used={n['region_id'] for p in phases(original) for n in p['notes']}
    js('source-feature-inventory',dict(record=record, used_regions=sorted(used),
       regions=[dict(region=i,used=i in used,reasons=legacy_reasons(src['tone'],src['bank'],r))
                for i,r in enumerate(original['first']['regions'])]))
    js('shared-plans',plans)
    stage('sample_conversion')
    converted,samples,adpcm=sample_converter(src['bank'],src['tone'],400000)
    pitch_overrides={}
    if post_sample_transform is not None:
        stage('sample_variant_transform')
        plans,samples,adpcm,pitch_overrides,transform_report=post_sample_transform(plans,samples,adpcm,src['tone'],driver)
        js('sample-transform',transform_report);js('shared-plans',plans)
    (out/'samples.adpcm').write_bytes(adpcm)
    js('instruments',dict(instruments=converted['instruments'],samples=samples))
    pitches={}
    stage('pitch_and_streams')
    for p in phases(plans):
        for n in p['notes']:
            r=p['regions'][n['region_id']];s=samples[n['sample_id']]
            assert s['source_geometry']==p['samples'][n['sample_id']]['source_geometry']
            identity=(n['region_id'],n['key'])
            pitches[identity]=pitch_overrides[identity] if identity in pitch_overrides else corrected_pitch(s['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents'])['register']
    pair=pack(plans,pitches,program_count=len(src['bank']['instruments']),ppqn=src['ppqn'],
              loop_start_tick=src['sequence'].get('loop_start_tick'),end_tick=src['sequence']['end_tick'])
    js('stream-profile',pair['profile'])
    for phase in ('first','steady'):
        if pair[phase] is None: continue
        (out/(phase+'.sfsc')).write_bytes(pair[phase])
        (out/(phase+'.groups')).write_bytes(pair[phase+'_groups'])
        js(phase+'-silent',pair[phase+'_silent'])
    stage('profile_fit')
    prof=profile(record,src['tone'],src['bank'],driver,plans,velocity=velocity,envelope=envelope,
                 allow_extended_lfo=allow_extended_lfo, eliminate_disabled_lfo=eliminate_disabled_lfo)
    (out/'profile.c').write_text(prof['c'])
    js('keyfits',prof['keyfits']);js('native-mapping',prof['mapping']);js('lfo-diagnostics',prof['lfo_diagnostics']);js('disabled-lfo-proofs',prof['disabled_lfo_proofs'])
    stage('staged_vab')
    disabled_effect_inputs=prove_disabled_effect_inputs(src['effects']) if prove_disabled_effect_inputs else None
    vh,report=stage_vab(plans,samples,adpcm,prof['keyfits'],src['tone'],disabled_effect_inputs)
    (out/'staged.vh').write_bytes(vh);js('staged-verification',report)
    manifest=dict(record=record,registration_count_not_distinct_title_count=65,title_identity_confirmed=record==31,
        status='ASSET_CANDIDATE_NOT_RUNTIME_OR_AUDIO_ACCEPTANCE',
        sample_bytes=len(adpcm),samples=len(samples),regions=len(plans['first']['regions']),
        native_programs=len(plans['first']['native_programs']),first_notes=len(plans['first']['notes']),
        steady_notes=None if plans['loop'] is None else len(plans['loop']['notes']),
        candidate_extended_envelope=any(k['fit'].get('status')=='CANDIDATE_NOT_QUALITY_APPROVED'for k in prof['keyfits']),
        extended_lfo_runtime_required=any(x['lfo']['frequency_code']!=20 or x['lfo']['pitch_depth_code']not in (0,4)or x['lfo']['pitch_wave']=='noise'or x['lfo']['amp_wave']=='noise'for x in prof['lfo_diagnostics']),
        feature_engine_policy=dict(extended_envelope_enabled=envelope is not legacy_envelope,extended_lfo_enabled=allow_extended_lfo),
        source_bgm_sha256=sha(raw),source_driver_sha256=sha(driver),
        files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in out.iterdir() if p.is_file()},
        limits=['No game BGM mapping, executable media or audible acceptance.',
                '400000 sample bytes is diagnostic cap, not an SPU allocation.',
                'Source effect send uses existing binary bus1/EON approximation.',
                'Dynamic bend/LFO, native voice competition and 60Hz Flush timing need runtime verification.'])
    js('compile-report',manifest)
    stage('complete')
    return manifest


def verified_sample_cache(record):
    """Reuse only the unchanged sample-converter output from pinned all65 run.
    Every sample and aggregate hash plus full source instrument geometry is
    checked. This does not assert new sample conversion for a cached record.
    """
    base=ROOT/'srwf-recovery/private/timer-all65-drybuild'
    manifest=json.loads((base/'batch-report.json').read_text())
    if manifest['source_sha256']!=BGM_SHA: raise ValueError('cache source revision')
    row=next(x for x in manifest['records']if x['record']==record)
    cache=base/f'layer-{record}'
    if row.get('stages',{}).get('sample_conversion')!='pass':
        return convert_bank, 'converted_current_run'
    ins=json.loads((cache/'instruments.json').read_text())
    data=(cache/'samples.adpcm').read_bytes()
    if sha(data)!=row['sample_sha256']: raise ValueError('cache aggregate hash')
    for sample in ins['samples']:
        lo=sample['bank_offset'];hi=lo+sample['adpcm_size']
        if sha(data[lo:hi])!=sample['sha256']:raise ValueError('cache individual sample hash')
    def cached(bank,tone,budget):
        if len(data)>budget:raise ValueError('cache exceeds budget')
        source=copy.deepcopy(bank)
        lookup={tuple(x['source_geometry']):x['sample_id']for x in ins['samples']}
        for instrument in source['instruments']:
            for r in instrument['regions']:
                if not r['valid']:continue
                key=tuple(r[x]for x in ('sample_relative_offset','pcm_bits','pcm_frames','loop_start_frames','loop_mode'))
                r['sample_id']=lookup[key]
        if source['instruments']!=ins['instruments']:raise ValueError('cache source geometry mismatch')
        return source,copy.deepcopy(ins['samples']),data
    return cached,'verified_unchanged_sample_converter_cache'
