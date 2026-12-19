"""Prepare separate first/steady SFSC v2 note/control streams, no tempo events.
Pitch values must be explicitly supplied by a verified sample conversion.
No runtime callback binding, default pitch, envelope choice or media generation.
"""
from layer_score import encode, decode
from itertools import groupby


def pack(plans, pitches, *, program_count, ppqn, loop_start_tick, end_tick):
    first, repeat = plans['first'], plans['loop']
    if (repeat is None) != (loop_start_tick is None):
        raise ValueError('loop profile/header disagreement')
    if repeat is not None and first['native_programs'] != repeat['native_programs']:
        raise ValueError('shared native table required')
    profile = dict(program_count=program_count, sample_count=len(first['samples']),
        regions=[dict(program=r['source_program'],sample=r['sample_id'])for r in first['regions']])
    result = dict(profile=profile, first=None, steady=None)
    for name, p in [('first', first), ('steady', repeat)]:
        if p is None: continue
        if p['regions'] != first['regions'] or p['samples'] != first['samples']:
            raise ValueError('shared region/sample table required')
        ordered = []
        for n in p['notes']:
            if name=='steady' and n['event_order'] <= plans['loop_start_event_order']:
                raise ValueError('intro note in steady stream')
            key = (n['region_id'], n['key'])
            if key not in pitches: raise ValueError('explicit converted pitch missing')
            row=dict(type='note', tick=n['tick'], channel=n['channel'],key=n['key'],
                     velocity=n['velocity'],program=n['program'],sample=n['sample_id'],
                     region=n['region_id'],pitch=pitches[key],duration=n['duration'])
            ordered.append((n['tick'],n['event_order'],row,n))
        for c in p['controls_and_flow']:
            kind=c['type']
            if kind in ('loop_start','loop_end','rest','counted_reference','duration_extension'):continue
            if kind not in ('controller','program','bend'):raise ValueError('unresolved source event')
            if name=='steady' and c['event_order'] <= plans['loop_start_event_order']:
                raise ValueError('intro control in steady stream')
            row=dict(type=kind,tick=c['tick'],channel=c['channel'],value=c['value'])
            if kind=='controller':row['controller']=c['controller']
            ordered.append((c['tick'],c['event_order'],row,None))
        ordered.sort(key=lambda x:x[:2]);rows=[x[2]for x in ordered]
        if name=='steady' and any(r['tick']<loop_start_tick for r in rows):
            raise ValueError('steady event before loop tick')
        sizes=[];seen=set()
        for (_,order), grouped in groupby(ordered,key=lambda x:x[:2]):
            items=list(grouped)
            if order in seen:raise ValueError('source event order repeated at different tick')
            seen.add(order)
            if items[0][2]['type']!='note':
                if len(items)!=1:raise ValueError('control/note source order collision')
                sizes.append(0);continue
            if not 1<=len(items)<=32:raise ValueError('source layer group capacity')
            head=items[0][2]
            for j,item in enumerate(items):
                row,note=item[2:]
                if note is None or note['layer_index']!=j or note['layer_count']!=len(items):raise ValueError('source layer order/count')
                if any(row[k]!=head[k]for k in ('tick','channel','key','velocity','program','duration')):raise ValueError('inconsistent source note group')
            sizes.extend([len(items)]+[0]*(len(items)-1))
        result[name+'_groups']=bytes(sizes)
        silent=[]
        for n in sorted(p.get('silent_notes',[]),key=lambda n:(n['tick'],n['event_order'])):
            if name=='steady' and n['event_order']<=plans['loop_start_event_order']:raise ValueError('intro silent note in steady')
            if n['event_order'] in seen:raise ValueError('silent/source order collision')
            seen.add(n['event_order'])
            if not 0<=n['tick']<=end_tick or not 0<n['duration']<=0x7fffff:raise ValueError('silent timer bounds')
            before=sum((x[0],x[1])<(n['tick'],n['event_order'])for x in ordered)
            silent.append(dict(before_event_index=before,tick=n['tick'],duration=n['duration'],channel=n['channel'],key=n['key']))
        result[name+'_silent']=silent
        header=dict(ppqn=ppqn,loop_start_tick=loop_start_tick,end_tick=end_tick)
        data=encode(rows,profile=profile,**header)
        if decode(data,profile=profile)!=(header,rows):raise ValueError('roundtrip')
        result[name]=data
    return result
