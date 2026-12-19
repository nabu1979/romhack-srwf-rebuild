"""Execute the final linked leaf fixture in the existing synthetic MIPS-I VM."""
from pathlib import Path
import argparse
import contextlib
import json
import sys

P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-recovery/private/native-entry-reconstruction'))
from test_linked import VM


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True)
    b=ap.parse_args().build.resolve();m=VM(b);cases=[]
    def engine():
        return {n:m.bytes(m.sy[n],size)for n,size in
                [('records',1296),('shadow',384),('dirty',24),('kon',4),('kof',4),('spu',384)]}
    with (b/'instruction.log').open('w')as log,contextlib.redirect_stdout(log):
        for v in range(24):
            assert m.call('setup',(v,),align=0)==0
            assert m.call('publish',align=0)==0
            before=engine();at=len(m.calls)
            assert m.call('apply',(0x1234,),align=0)==0
            row=m.calls[at];after=engine()
            assert int.from_bytes(after['spu'][v*16+4:v*16+6],'little')==0x1234
            assert after['kon']==before['kon']and after['kof']==before['kof']
            cases.append(dict(kind='live',voice=v,instructions=row['instructions']))
            assert m.call('stop_capture',align=0)==0
            assert m.call('publish_tail',align=0)==0
            before=engine();at=len(m.calls)
            assert m.call('apply',(0x2345,),align=0)==0
            row=m.calls[at];after=engine()
            assert after['records']==before['records']
            assert after['kon']==before['kon']and after['kof']==before['kof']
            cases.append(dict(kind='tail',voice=v,instructions=row['instructions']))
            before=engine()
            assert m.call('old_apply',(1111,),align=0)==1 and engine()==before
            m.call('steal',align=0);before=engine()
            assert m.call('apply',(1111,),align=0)==1 and engine()==before
        for mode in ('cancel','new_session','mutate_backing','reassign_same_tuple','disable'):
            assert m.call('setup',(7,),align=0)==0 and m.call('publish',align=0)==0
            m.call(mode,align=0);before=engine()
            assert m.call('apply',(1111,),align=0)==1 and engine()==before
            cases.append(dict(kind='stale',reason=mode))
    report=dict(status='PASS_LINKED_MIPS_I_LEAF_FIXTURE',resident_sha256=m.meta['resident_sha256'],
        cases=cases,case_count=len(cases),all_24_live_tail_positions=True,
        load_delay_hazards=len(m.load_hazards),
        max_live_apply_fixture_instructions=max(r['instructions']for r in cases if r['kind']=='live'),
        max_tail_apply_fixture_instructions=max(r['instructions']for r in cases if r['kind']=='tail'),
        limits=['Synthetic RAM/SPU sink, not actual MMIO/IRQ or game execution.',
                'Instruction counts include the thin fixture call; not cycles or latency.',
                'Incoming C stack aligned8; no IRQ veneer exists yet.'])
    (b/'mips-test-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k!='cases'},indent=2))


if __name__=='__main__':main()
