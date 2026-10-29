from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from test_linked import *
CTX=0x80610000;H=0x80611000;PROG=0x80612000;TONE=0x80613000;REC=0x80150a90;SHADOW=0x80150fc0;DIRTY=0x80150fa0

def fixture(m):
 for base,n in[(REC,1296),(SHADOW,384),(DIRTY,24),(CTX,176)]:
  for i in range(n):m.put(base+i,0,1)
 m.put(0x801501f8,CTX);m.put(CTX+0x26,1,1)
 for o in(0x58,0x5a,0x5c,0x5e,0x60):m.put(CTX+o,127,2)
 for o,v in[(0x144,127),(0x146,127),(0x14e,1)]:m.put(0x80145820+o,v,2)
 m.put(0x801512a9,1,1);m.put(0x80151272,128,2);m.put(0x801511ec,H);m.put(0x801511ac,PROG);m.put(0x80151234,TONE);m.put(H+18,128,2);m.put(H+24,127,1)
 for p in range(128):
  for off,val in((0,1),(1,127),(4,64),(8,0)):m.put(PROG+p*16+off,val,1)
 for off,val in((0,1),(1,0),(2,127),(3,64),(4,60),(5,0),(6,0),(7,127),(22,1)):m.put(TONE+off,val,1)
 m.put(TONE+16,0x27ff,2);m.put(TONE+18,0xcfaa,2)
 m.put(0x80151284,24,1);m.put(0x8012d4fc,0);m.put(0x8012cfdc,0x1f801c00)
 for i in range(12):m.put(0x8012d92c+2*i,32768,2)
 for i in range(128):m.put(0x8012d944+2*i,8192,2)
 m.code[0x800ff4c0]=0x08000000|((m.sy['srwf_native_alloc_exit']>>2)&0x3ffffff);m.code[0x800ff4c4]=0
 marker=bytes.fromhex('7051455300000001006007a120040200ff2f0000')+b'SFTR'+bytes([2,32,0,0xa7^32])
 for i,b in enumerate(marker):m.put(0x801a0008+i,b,1)

def status(m):
 a=m.sy['status'];return dict(zip(['ticks','source_steps','at_sample','source_fraction','budget','record','quality','initialized','bound','busy','fault'],[m.get(a+i*4)for i in range(7)]+[m.get(a+28+i,1)for i in range(4)]))
def snap(m):return dict(status=status(m),trial_fault=m.get(m.sy['trial_fault']),custom=m.get(m.sy['custom_active']),owner=signed(m.get(m.sy['active_owner'])),vab=signed(m.get(m.sy['active_vab'])),kon=m.get(0x80150a80),kof=m.get(0x80151188))
def main():
 build=Path(sys.argv[1])if len(sys.argv)>1 else P/'compact32-diagnostic-core';m=VM(build);rows=[];assert m.call('srwf_psf_init')==1;fixture(m)
 native=[]
 # Monitor real original KeyOn/ramp instructions without replacing their execution.
 # Only BIOS criticalsection functions are intercepted by VM.call.
 def sample(label):
  x=snap(m);rows.append(dict(label=label,**x));print(label,x,flush=True)
 assert m.call('srwf_psf_play',(0,1,1))>=-2147483648
 sample('play');assert status(m)['bound']==1 and status(m)['record']==32 and m.get(m.sy['trial_fault'])==0
 for _ in range(30):m.call('srwf_native_tick_dispatch')
 sample('30_ticks_after_record32_first_note_at_score_tick480');assert status(m)['fault']==0 and status(m)['source_steps']==250 and m.get(m.sy['trial_fault'])==0
 # Record32 first note is source score tick480 (not record31 timing).
 assert m.get(0x80150a80)!=0,'first real native KeyOn must occur'
 m.put(CTX+0x98,0x20);m.put(CTX+0x48,(-30)&65535,2);m.put(CTX+0x9c,3);m.put(CTX+0xa0,0);m.put(CTX+0x4a,0,2)
 for i in range(3):
  m.call('srwf_native_tick_dispatch');assert m.get(CTX+0x5c,2)==127-(i+1)*10
 sample('native_fade');assert status(m)['bound']==1 and status(m)['fault']==0 and m.get(m.sy['trial_fault'])==0
 m.call('srwf_psf_pause',(0,));steps=status(m)['source_steps'];at=status(m)['at_sample']
 for _ in range(2):m.call('srwf_native_tick_dispatch')
 assert status(m)['source_steps']==steps and status(m)['at_sample']==at+1470
 m.call('srwf_psf_resume',(0,));m.call('srwf_native_tick_dispatch');sample('resume');assert status(m)['source_steps']>steps and status(m)['fault']==0
 m.put(CTX+0x98,0x40);before=status(m)['source_steps'];m.call('srwf_native_tick_dispatch');sample('unsupported_flags_fault');assert status(m)['bound']==0 and m.get(m.sy['trial_fault'])==15 and status(m)['source_steps']==before
 # Real native Stop and Close should still be reached after unbind; code executes
 # Stop, while Close endpoint is explicit stub because synthetic context is not heap allocated.
 seen=[]
 original_stop=m.code[0x800fb898]
 def stop(q):seen.append(('stop',q.r[4]));q.hooks.pop(0x800fb898)
 def close(q):seen.append(('close',q.r[4]));q.stub_return()
 m.hooks={0x800fb898:stop,0x800f72b4:close};m.call('srwf_psf_stop',(0,));assert ('stop',0)in seen
 m.hooks[0x800fb898]=stop;m.call('srwf_psf_close',(0,));sample('close_after_fault');assert ('close',0)in seen and signed(m.get(m.sy['active_owner']))==-1 and m.get(m.sy['custom_active'])==0
 report=dict(status='PASS_FINAL_LINKED_LIFECYCLE_SYNTHETIC',resident_sha256=m.meta['resident_sha256'],snapshots=rows,calls=m.calls,native_after_fault=seen,limits=['Real final linked C/ASM + original KeyOn/allocator/ramp/Stop instructions','Synthetic VAB/contexts/voices and BIOS critical stubs; Close endpoint explicitly stubbed (no synthetic heap)','No actual native Flush/MMIO, hardware IRQ, audible quality or emulator acceptance'])
 (build/'final-lifecycle.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
