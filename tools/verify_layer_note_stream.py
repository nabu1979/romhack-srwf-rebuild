"""Private paired note/control codec check; no PCM conversion or media build."""
import hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
from layer_note_stream import pack
from layer_score import decode
from spu_loop_resample import corrected_pitch
ROOT=Path(__file__).resolve().parents[1]

def main():
    raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
    reports=[]
    for record in (31,26):
        folder=ROOT/f'private/layer_conversion_{record}'
        ins=json.loads((folder/'instruments.json').read_text())
        ev=json.loads((folder/'events.json').read_text())
        t,s,end,_=struct.unpack_from('>4I',raw,record*16)
        base=s+struct.unpack_from('>I',raw,s+2)[0]
        seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],end)
        plans=unify(plan_loop_carry(seq,inspect(raw[t:s])))
        pitches={}
        for p in (plans['first'],plans['loop']):
            if p is None:continue
            for n in p['notes']:
                region=p['regions'][n['region_id']];sample=ins['samples'][n['sample_id']]
                if sample['source_geometry']!=p['samples'][n['sample_id']]['source_geometry']:raise ValueError('converted sample mismatch')
                pitches[n['region_id'],n['key']]=corrected_pitch(sample['resample_plan'],n['key'],region['unity_key'],region['fine_tune_cents'])['register']
        pair=pack(plans,pitches,program_count=len(ins['instruments']),ppqn=ev['ppqn'],
                  loop_start_tick=seq.get('loop_start_tick'),end_tick=seq['end_tick'])
        old=decode((folder/'score-v2.bin').read_bytes(),profile=pair['profile'])[1]
        first=decode(pair['first'],profile=pair['profile'])[1]
        if first!=[r for r in old if r['type']!='tempo']:raise ValueError('first note/control regression')
        row=dict(record=record,first_note_control_exact=True,first_bytes=len(pair['first']),steady_bytes=len(pair['steady']),
                 first_events=len(first),steady_events=len(decode(pair['steady'],profile=pair['profile'])[1]),embedded_tempo_events=0,first_source_groups=sum(x>0 for x in pair['first_groups']),steady_source_groups=sum(x>0 for x in pair['steady_groups']),first_silent_timers=len(pair['first_silent']),steady_silent_timers=len(pair['steady_silent']))
        reports.append(row)
    result=dict(scope='Separate first/steady SFSC v2 streams, no embedded tempo; codec only, not a player',records=reports)
    (ROOT/'manifests/layer-note-streams.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
