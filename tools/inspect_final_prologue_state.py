#!/usr/bin/env python3
"""Read prologue and music clocks only after authenticating combined Final code."""
import argparse,json,struct,subprocess,sys
from pathlib import Path
from inspect_f_skip_state import read_state
p=argparse.ArgumentParser(description=__doc__)
for k in ('state','boot','out'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
subprocess.run([sys.executable,str(Path(__file__).with_name('inspect_final_boot_probe.py')),'--state',str(a.state),'--boot',str(a.boot),'--out',str(a.out)],check=True)
j=json.loads(a.out.read_text());_,ram=read_state(a.state.read_bytes());w=lambda a:struct.unpack_from('<I',ram,a-0x80000000)[0]
state=w(0x801479ec);j['vblank']=w(0x801310a4);j['vm_operand']=hex(w(0x80147900));j['held']=struct.unpack_from('<H',ram,0x153b5c)[0];j['pressed']=struct.unpack_from('<H',ram,0x153b5a)[0]
if 0x80000000<=state<=0x801ff000:j['local_vm']={'state':hex(state),'threads':w(state)&65535,'signal':w(state+0xa28),'wait_pc':hex(w(state+36)),'wait_op':w(state+48)}
j['limits']=['Single authenticated state; compare intervals to establish acceleration and music clock behavior.']
a.out.write_text(json.dumps(j,indent=2)+'\n')
