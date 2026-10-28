"""Private source-tick loop carry census; no media or audio output."""
import hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from layer_continuation import expand,carried_controls
ROOT=Path(__file__).resolve().parents[1]

def main():
    raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
    rows=[]
    for i in range(65):
        t,s,e,_=struct.unpack_from('>4I',raw,i*16)
        base=s+struct.unpack_from('>I',raw,s+2)[0]
        q=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],e)
        p=unify(plan_loop_carry(q,inspect(raw[t:s])))
        n=3 if p['loop'] is not None else 1
        timeline=expand(p,loop_start_tick=q.get('loop_start_tick'),end_tick=q['end_tick'],traversals=n)
        snaps=carried_controls(timeline)
        by_key={(x['traversal'],x['event_order'],x['layer_index']):x['state']for x in snaps}
        changed=sum(by_key.get((0,x['event_order'],x['layer_index']))!=x['state']for x in snaps if x['traversal']==1)
        gates=[x for x in timeline if x['type']=='note'and x['traversal']==0 and x['gate_due']>q['end_tick']]
        rows.append(dict(record=i,traversals=n,events=len(timeline),raw_control_snapshot_changes_first_to_steady=changed,
                         first_gate_deadlines_beyond_end=len(gates), has_note_loop=p['loop'] is not None))
    result=dict(scope='Source tick fixture only; raw controller snapshots not opcode semantics; release tails, tempo and physical allocation excluded',
                records=rows,gate_carry_records=[x['record']for x in rows if x['has_note_loop'] and x['first_gate_deadlines_beyond_end']],
                raw_control_carry_records=[x['record']for x in rows if x['raw_control_snapshot_changes_first_to_steady']])
    (ROOT/'private/layer-continuation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='records'},indent=2))
if __name__=='__main__':main()
