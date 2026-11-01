#!/usr/bin/env python3
"""Read the bounded native-tick PC/queue/VM trace without resuming a game."""
import argparse,collections,hashlib,json,struct
from pathlib import Path
from inspect_f_skip_state import read_state

def analyze(raw,build,image):
    if hashlib.sha256(image).hexdigest()!=build['image_sha256']:raise ValueError('probe image')
    _,ram=read_state(raw)
    for lo,hi in build['code_ranges']:
        if not 0x80700000<=lo<hi<=0x8070f000:raise ValueError('probe code bounds')
        if ram[lo-0x80000000:hi-0x80000000]!=image[lo-0x80700000:hi-0x80700000]:raise ValueError('live probe code')
    for a,_,after in build['patches']:
        if ram[a-0x80000000:a-0x80000000+len(bytes.fromhex(after))]!=bytes.fromhex(after):raise ValueError('probe callsite')
    def words(a,n):
        if not 0x80700000<=a<=0x8070f040-4*n:raise ValueError('trace bounds')
        return struct.unpack_from('<'+'I'*n,ram,a-0x80000000)
    s=build['symbols'];count=words(s['pc_count'],1)[0]
    if not 0<count<=1800:raise ValueError('sample capacity')
    rows=[words(s['pc_rows']+32*i,8)for i in range(count)]
    phases=[]
    for x in rows:
        if not phases or phases[-1]['vm_operand']!=x[6]:phases.append(dict(vm_operand=x[6],first_vsync=x[0],last_vsync=x[0],samples=1,max_pending=x[3]))
        else:
            p=phases[-1];p['last_vsync']=x[0];p['samples']+=1;p['max_pending']=max(p['max_pending'],x[3])
    return dict(state_sha256=hashlib.sha256(raw).hexdigest(),source_state_sha256=build['source_state_sha256'],
        probe_sha256=build['image_sha256'],trace_sha256=hashlib.sha256(b''.join(struct.pack('<8I',*x)for x in rows)).hexdigest(),
        rows=count,full=count==1800,first_vsync=rows[0][0],last_vsync=rows[-1][0],max_pending=max(x[3]for x in rows),
        bios_copy_samples=sum(0xbfc02b50<=x[1]<0xbfc02b8c for x in rows),
        bios_clear_samples=sum(0xbfc02b8c<=x[1]<0xbfc02bc8 for x in rows),
        epc_histogram=[dict(pc=hex(pc),samples=n)for pc,n in collections.Counter(x[1]for x in rows).most_common(20)],phases=phases,
        limits=['Finite native-tick samples have instrumentation cost; full buffers omit later events.',
                'EPC may reflect a critical-section syscall return. Samples are not CPU-time percentages.',
                'VM operands locate script phases; input timing must be controlled separately.',
                'This reader authenticates diagnostic code and callsite; package authentication belongs to the input builder.'])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--state',type=Path,required=True);ap.add_argument('--probe',type=Path,required=True);a=ap.parse_args()
    print(json.dumps(analyze(a.state.read_bytes(),json.loads((a.probe/'build.json').read_text()),(a.probe/'probe.bin').read_bytes()),indent=2))
