"""Asset-free C/Python differential fixture. Uses an existing host C compiler."""
import ctypes as C
import json,subprocess,tempfile
from pathlib import Path
from source_tempo_state import Segment,TempoState
ROOT=Path(__file__).resolve().parents[1]
class CS(C.Structure):_fields_=[('duration_ticks',C.c_uint32),('tempo',C.c_uint32)]
class State(C.Structure):_fields_=[('segments',C.POINTER(CS))]+[(n,C.c_uint32)for n in ('count','ppqn','loop_index','current_index','remaining_q8','increment_q8')]
class Result(C.Structure):_fields_=[(n,C.c_uint32)for n in ('transition','segment','decrement_q8','note_path_increment_q8','remaining_q8')]

def main():
    with tempfile.TemporaryDirectory() as temp:
        lib=Path(temp)/'tempo.so'
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(ROOT/'driver/srwf_source_tempo.c'),'-o',str(lib)],check=True)
        dll=C.CDLL(str(lib));dll.srwf_source_tempo_init.argtypes=[C.POINTER(State),C.POINTER(CS)]+[C.c_uint32]*5
        dll.srwf_source_tempo_step.argtypes=[C.POINTER(State),C.POINTER(Result)]
        segments=[Segment(0,331491),Segment(3,377358),Segment(500,500000),Segment(0,240000)]
        table=(CS*len(segments))(*[CS(s.duration_ticks,s.tempo)for s in segments])
        comparisons=0
        for current,residual,loop in [(0,0,0),(1,651,1),(2,128000,0),(3,0,2)]:
            state=State();result=Result();model=TempoState(segments,ppqn=480,loop_index=loop,current_index=current,remaining_q8=residual)
            if dll.srwf_source_tempo_init(C.byref(state),table,len(segments),480,loop,current,residual):raise ValueError('C init')
            for _ in range(10000):
                if dll.srwf_source_tempo_step(C.byref(state),C.byref(result)):raise ValueError('C step')
                expected=model.step();actual={name:getattr(result,name)for name,_ in Result._fields_}
                if actual!=expected:raise ValueError((actual,expected))
                comparisons+=1
        print(json.dumps(dict(scope='asset-free isolated C/Python tempo differential',calls=comparisons,all_fields_match=True)))
if __name__=='__main__':main()
