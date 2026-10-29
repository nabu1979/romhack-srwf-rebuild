"""Conditional plateau-RR0 compiler lowering. No hardware/runtime claim or fit.
Only duration fields may change. Original gates are retained in provenance.
"""
from dataclasses import dataclass,asdict
from collections import defaultdict
from copy import deepcopy
from math import ceil


def integer(x,lo,hi,label):
    if type(x)is not int or not lo<=x<=hi:raise ValueError(label)
    return x

def divup(a,b):return (a+b-1)//b

@dataclass(frozen=True)
class TargetContract:
    # Explicit target-time contract: an ordinary callback interval spans >=P
    # output samples; relative KON onset/end/KOFF displacement is <=H samples.
    target_callback_min_samples:int
    kon_to_koff_delay_max_samples:int
    extra_callback_margin:int=0
    # Matches the existing target runtime source-step batching, not SS timing.
    updates_numerator:int=44100
    updates_denominator:int=5280
    def validate(self):
        integer(self.target_callback_min_samples,1,0x7fffffff,'callback samples')
        integer(self.kon_to_koff_delay_max_samples,0,0x7fffffff,'KON/KOFF displacement')
        integer(self.extra_callback_margin,0,100000,'extra callbacks')
        integer(self.updates_numerator,1,0x7fffffff,'updates numerator')
        integer(self.updates_denominator,1,0x7fffffff,'updates denominator')
        if self.updates_numerator<self.updates_denominator:raise ValueError('at least one source update per callback required by this proof')


def sample_bound(decoded_frames,pitch,max_increment,contract):
    contract.validate();integer(decoded_frames,1,0x7fffffff,'decoded frames');integer(pitch,1,0x3fff,'pitch');integer(max_increment,1,65535,'increment')
    frames=divup(decoded_frames*4096,pitch)
    callbacks=divup(frames+contract.kon_to_koff_delay_max_samples,contract.target_callback_min_samples)+contract.extra_callback_margin
    updates=divup(callbacks*contract.updates_numerator,contract.updates_denominator)
    # Startup initial_note_q8 may be0, yielding residual exactly -max_increment.
    # Require D*256 > N*max_increment, not merely >=, so even that edge
    # cannot expire one update early when the product is divisible by256.
    duration=(updates*max_increment)//256+1
    integer(duration,1,0x7fffff,'duration overflow')
    return dict(decoded_frames=decoded_frames,target_pitch=pitch,output_samples_through_terminal=frames,
        minimum_callback_gap=callbacks,minimum_gate_update_count=updates,duration_ticks=duration,
        maximum_allowed_relative_KON_to_KOFF_displacement_samples=callbacks*contract.target_callback_min_samples-frames,
        remaining_margin_after_declared_displacement_samples=callbacks*contract.target_callback_min_samples-frames-contract.kon_to_koff_delay_max_samples)


def clusters(items):
    """Rows include start/end. Touching endpoints do not overlap: offs precede ons."""
    out=[];group=[];end=None
    for x in sorted(items,key=lambda x:(x['start'],x['iteration'],x['order'])):
        if group and x['start']>=end:out.append((group,end));group=[]
        group.append(x);end=max(end if group[:-1] else x['end'],x['end'])
    if group:out.append((group,end))
    return out


def compile_gates(plans,certificates,*,loop_start_tick,end_tick,max_increment,contract):
    """Return (new_plans, proof). certificates cover every eligible region used.
    A certificate is an explicit source-semantic/converted-sample prerequisite:
    source envelope, modulation flags, converted length, fixed pitch. It is NOT
    automatically a physical time certificate; contract remains conditional.
    """
    contract.validate();integer(max_increment,1,65535,'increment')
    if 'rr0_gate_lowering' in plans:raise ValueError('already lowered; supply original source plan')
    first=plans['first'];repeat=plans['loop'];looping=repeat is not None
    if looping!=(loop_start_tick is not None):raise ValueError('loop/header disagreement')
    integer(end_tick,1,0x7fffff,'end tick')
    if looping:integer(loop_start_tick,0,end_tick-1,'loop start')
    period=end_tick-loop_start_tick if looping else None
    if looping and any(repeat[k]!=first[k]for k in ('regions','samples','native_programs')):raise ValueError('first/steady shared tables differ')
    if not certificates:raise ValueError('no explicit eligibility certificates')
    bounds={}
    for rid,c in certificates.items():
        integer(rid,0,len(first['regions'])-1,'region id');r=first['regions'][rid]
        e=c['envelope'];required={'attack':31,'decay1':0,'decay2':0,'release':0,'decay_level':0,'hold':False,'loop_start_link':False}
        if any(e.get(k)!=v for k,v in required.items()):raise ValueError('not certified plateau RR0')
        if r['loop_mode']!='off' or c['terminal_flags']!=1:raise ValueError('not finite nonrepeating oneshot')
        if any(c.get(k)!=0 for k in ('hardware_pitch_lfo_depth','hardware_amp_lfo_depth','software_peg','software_plfo','portamento')):raise ValueError('unbounded modulation')
        if c['decoded_frames']<r['pcm_frames']+28 or c['decoded_frames']%28:raise ValueError('terminal-block geometry')
        if r['key_low']!=r['key_high'] or c['key']!=r['key_low']:raise ValueError('single fixed key proof required')
        bounds[rid]=sample_bound(c['decoded_frames'],c['pitch'],max_increment,contract)
    selected={};groups={};affected_keys=set();affected_channels=set()
    for name,plan in [('first',first),('steady',repeat)]:
        if plan is None:continue
        byorder=defaultdict(list)
        for n in plan['notes']:byorder[n['event_order']].append(n)
        chosen=[]
        for order,ns in byorder.items():
            if not any(n['region_id'] in bounds for n in ns):continue
            if any(n['region_id'] not in bounds for n in ns):raise ValueError('mixed eligible/ineligible layers in one source group')
            head=ns[0]
            integer(head['tick'],loop_start_tick if name=='steady'else 0,end_tick,'source note tick')
            integer(head['duration'],1,0x7fffff,'original gate duration')
            for n in ns:
                r=first['regions'][n['region_id']];c=certificates[n['region_id']]
                if n['key']!=c['key'] or n['program']!=r['source_program'] or n['sample_id']!=r['sample_id']:raise ValueError('note contradicts fixed region/key/sample certificate')
            if any(any(n[k]!=head[k]for k in ('tick','duration','channel','key','program'))for n in ns):raise ValueError('inconsistent source group')
            if sorted(n['layer_index']for n in ns)!=list(range(len(ns))) or any(n['layer_count']!=len(ns)for n in ns):raise ValueError('layer identity')
            minimum=max(bounds[n['region_id']]['duration_ticks']for n in ns)
            duration=max(head['duration'],minimum)
            integer(duration,1,0x7fffff,'duration')
            if looping and duration>period:raise ValueError('loop-connected duration exceeds period')
            key=(head['channel'],head['key']);affected_keys.add(key);affected_channels.add(head['channel'])
            chosen.append(dict(order=order,start=head['tick'],end=head['tick']+duration,key=key,original_duration=head['duration'],bound_duration=minimum,regions=[n['region_id']for n in ns]))
        groups[name]=byorder;selected[name]=chosen
    if not selected['first']:raise ValueError('no affected used source groups')
    # Refuse hidden channel/key off commands and unknown pitch trajectories.
    for plan in (first,repeat):
        if plan is None:continue
        for n in plan['notes']:
            if(n['channel'],n['key'])in affected_keys and n['region_id']not in bounds:raise ValueError('mixed same-key semantic class')
        for n in plan.get('silent_notes',[]):
            if(n['channel'],n['key'])in affected_keys:raise ValueError('silent same-key timer can release the candidate')
        for c in plan['controls_and_flow']:
            if c.get('channel')in affected_channels and c['type']=='bend':raise ValueError('fixed pitch contradicted by bend')
    deadlines={};cluster_report=[]
    if looping:
        # A finite periodic overlap component has width <= period. Wider means
        # it overlaps its own period translation and hence is infinite. Six
        # copies provide complete context for central copies0 and1.
        expanded=[]
        for iteration in range(-2,4):
            for n in selected['steady']:expanded.append(dict(n,start=n['start']+iteration*period,end=n['end']+iteration*period,iteration=iteration))
        for key in affected_keys:
            rows=[n for n in expanded if n['key']==key]
            for ns,end in clusters(rows):
                central=[n for n in ns if n['iteration']in(0,1)]
                if not central:continue
                if end-ns[0]['start']>period:raise ValueError('infinite periodic same-key overlap cluster')
                for n in central:
                    d=end-n['start'];old=deadlines.setdefault(('steady',n['order']),d)
                    if old!=d:raise ValueError('steady cluster did not reach a fixed point')
                if any(n['iteration']==0 for n in ns):cluster_report.append(dict(scope='steady',channel=key[0],key=key[1],start_tick=ns[0]['start'],end_tick=end,groups=len(ns),crosses_loop_seam=any(n['iteration']!=ns[0]['iteration']for n in ns)))
    expanded=[dict(n,iteration=0)for n in selected['first']]
    if looping:
        for iteration in range(1,4):
            expanded += [dict(n,start=n['start']+iteration*period,end=n['end']+iteration*period,iteration=iteration)for n in selected['steady']]
    for key in affected_keys:
        for ns,end in clusters([n for n in expanded if n['key']==key]):
            wanted=[n for n in ns if n['iteration']==0]
            if not wanted:continue
            if any(n['iteration']==3 for n in ns):raise ValueError('first-pass future cluster not finitely closed')
            for n in wanted:deadlines['first',n['order']]=end-n['start']
            cluster_report.append(dict(scope='first',channel=key[0],key=key[1],start_tick=ns[0]['start'],end_tick=end,groups=len(ns),crosses_loop_seam=any(n['iteration']for n in ns)))
    # Prove streamed controls do not affect the newly audible post-source-gate
    # interval, including later loop copies. Changes after each sample-bound
    # interval are harmless to already silent samples, even if cluster timers
    # remain live. External game controls remain an explicit separate contract.
    collisions=[]
    for name in selected:
        iterations=(0,)if name=='first'else(1,2)
        for iteration in iterations:
            shift=iteration*period if looping else 0
            for n in selected[name]:
                low=n['start']+shift+n['original_duration'];high=n['end']+shift
                for ci in range(4 if looping else 1):
                    cp=first if ci==0 else repeat;cs=ci*period if looping else 0
                    for c in cp['controls_and_flow']:
                        if c.get('channel')==n['key'][0] and c['type']in('controller','program','bend')and low<=c['tick']+cs<high:
                            collisions.append(dict(phase=name,event_order=n['order'],control_order=c['event_order'],control_tick=c['tick']+cs))
    if collisions:raise ValueError(('post-gate controller collision',collisions))
    out=deepcopy(plans);provenance=[];diff=[]
    for name,plan in [('first',out['first']),('steady',out['loop'])]:
        if plan is None:continue
        for n in plan['notes']:
            k=name,n['event_order']
            if k not in deadlines:continue
            old=n['duration'];new=deadlines[k];integer(new,old,0x7fffff,'cluster duration')
            row=dict(phase=name,event_order=n['event_order'],layer_index=n['layer_index'],region=n['region_id'],tick=n['tick'],original_duration=old,individual_duration=max(old,bounds[n['region_id']]['duration_ticks']),lowered_duration=new)
            provenance.append(row)
            if new!=old:diff.append(row);n['duration']=new
    # Exact structural diff: all fields but selected duration are identical.
    check=deepcopy(out)
    for name in ('first','loop'):
        if check[name]is not None:
            original={(n['event_order'],n['layer_index']):n['duration']for n in plans[name]['notes']}
            for n in check[name]['notes']:n['duration']=original[n['event_order'],n['layer_index']]
    if check!=plans:raise AssertionError('non-duration modification')
    proof=dict(status='CONDITIONAL_COMPILER_CANDIDATE_NOT_PHYSICAL_TIME_OR_AUDIO_ACCEPTANCE',contract=asdict(contract),max_increment_q8=max_increment,region_bounds=bounds,provenance=provenance,event_diff=diff,clusters=cluster_report,streamed_controller_collisions=0,
       release_semantics={'natural_gate':'KOff after certified sample-silent bound; not a source RR0 release fit','forced_stop_pause_cancel':'ordinary existing force path; finite target release is a separately selected emergency-stop policy, not source RR0 approximation','target_release_bits_selected':False},
       proof_limits=['Target callback/sample-time and KON/KOFF displacement values are caller declarations, not measured by compiler.','Source plateau-before-gate, fixed converted pitch, valid target terminal semantics and external control compatibility remain prerequisite certificates.','Native IRQ/queue mode, physical allocator/SE pressure, final profile and media are not established by this transform.'])
    out['rr0_gate_lowering']={'version':1,'conditional':True}
    return out,proof
