#!/usr/bin/env python3
"""Inject a checked, isolated Final skip component into a copied private state.
Diagnostic only: no media change or claim of a production memory lifetime.
"""
import argparse,ctypes,hashlib,json,struct,subprocess,sys
from pathlib import Path
from inspect_f_skip_state import read_state
from build_f_skip_input_probe import verify_fixed_gp
from inspect_final_skip_contract import FINAL_SHA

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('state','boot','component','contract','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--replace-build',type=Path,help='replace an authenticated idle diagnostic component')
    a=p.parse_args()
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    m=json.loads((a.component/'report.json').read_text());contract=json.loads(a.contract.read_text());elf=(a.component/'skip.elf').read_bytes()
    if m['final_sha256']!=FINAL_SHA or contract['final_sha256']!=FINAL_SHA or hashlib.sha256(elf).hexdigest()!=m['elf_sha256'] or not m['host_tests_passed']:raise ValueError('isolated Final component identity')
    a.out.mkdir()
    subprocess.run([sys.executable,str(Path(__file__).with_name('inspect_final_boot_probe.py')),'--state',str(a.state),'--boot',str(a.boot),'--out',str(a.out/'audio-auth.json')],check=True)
    raw=a.state.read_bytes();original,ram=read_state(raw);data=bytearray(original);start=data.index(b'\x03\0\0\0Bus')+71
    base=m.get('base',0x80700000);end=int(m['end'],16)
    if a.replace_build:
        old=json.loads(a.replace_build.read_text());old_image=(a.replace_build.parent/'skip.bin').read_bytes()
        if old['base']!=base or hashlib.sha256(old_image).hexdigest()!=old['sha256']:raise ValueError('replacement identity')
        if struct.unpack_from('<I',ram,old['symbols']['f_skip']-0x80000000)[0]>1:raise ValueError('cannot replace active battle')
        for lo,hi in old['code_ranges']:
            if ram[lo-0x80000000:hi-0x80000000]!=old_image[lo-base:hi-base]:raise ValueError('replacement code')
        for address,before,after in old['patches']:
            if struct.unpack_from('<I',ram,address-0x80000000)[0]!=after:raise ValueError('replacement hook')
            struct.pack_into('<I',data,start+address-0x80000000,before)
        data[start+base-0x80000000:start+base-0x80000000+len(old_image)]=bytes(len(old_image))
        ram=bytes(data[start:start+0x800000])
    limit=0x20000 if m.get('display') else 0x10000
    if base not in (0x80700000,0x80710000) or not base<end<base+limit or any(ram[base-0x80000000:end-0x80000000]):raise ValueError('diagnostic region not free')
    image=bytearray(end-base);off=struct.unpack_from('<I',elf,32)[0];ent,n=struct.unpack_from('<HH',elf,46);code=[];occupied=[]
    for i in range(n):
        r=struct.unpack_from('<10I',elf,off+i*ent)
        if not r[2]&2 or not r[5]:continue
        if not base<=r[3]<r[3]+r[5]<=end:raise ValueError('component section bounds')
        occupied.append((r[3],r[3]+r[5]))
        if r[1]!=8:image[r[3]-base:r[3]-base+r[5]]=elf[r[4]:r[4]+r[5]]
        if r[2]&4:verify_fixed_gp(elf[r[4]:r[4]+r[5]]);code.append([r[3],r[3]+r[5]])
    for segment in m.get('assets',[]):
        payload=(a.component/segment['file']).read_bytes();address=segment['address']
        if hashlib.sha256(payload).hexdigest()!=segment['sha256'] or not base<=address<address+len(payload)<=end:raise ValueError('asset identity/bounds')
        if any(address<hi and lo<address+len(payload) for lo,hi in occupied):raise ValueError('asset overlaps component')
        occupied.append((address,address+len(payload)))
        image[address-base:address-base+len(payload)]=payload
    symbols={x[2]:int(x[0],16) for line in subprocess.check_output(['nm',str(a.component/'skip.elf')],text=True).splitlines() if len(x:=line.split())==3}
    patches=[]
    targets=[(int(r['final_table_slot'],16),int(r['final_entry'],16),'f_skip_'+r['name'],'pointer') for r in contract['handlers']]
    if m.get('kind')=='portrait':targets=[(0x800760fc,0x27bdffc8,'f_portrait_request','jump'),(0x80076100,0xafb00018,None,'zero'),(0x8012a454,0x8006cb58,'f_portrait_finish','pointer')]
    for address,before,name,kind in targets:
        target=symbols[name] if name else 0
        if struct.unpack_from('<I',ram,address-0x80000000)[0]!=before or (name and not any(lo<=target<hi for lo,hi in code)):raise ValueError('handler preimage/target')
        value=(0x08000000|((target>>2)&0x3ffffff)) if kind=='jump' else target
        struct.pack_into('<I',data,start+address-0x80000000,value);patches.append([address,before,value])
    data[start+base-0x80000000:start+end-0x80000000]=image
    _,_,size,offset=struct.unpack_from('<4I',raw,200)
    if size!=len(data):raise ValueError('state data geometry')
    lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_compressBound.argtypes=[ctypes.c_size_t];lib.ZSTD_compressBound.restype=ctypes.c_size_t
    lib.ZSTD_compress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];lib.ZSTD_compress.restype=ctypes.c_size_t
    dst=ctypes.create_string_buffer(lib.ZSTD_compressBound(size));length=lib.ZSTD_compress(dst,len(dst),bytes(data),size,3)
    if length>=len(dst):raise ValueError('state compression')
    header=bytearray(raw[:offset]);struct.pack_into('<I',header,204,length);output=bytes(header)+dst.raw[:length]
    if read_state(output)[0]!=bytes(data):raise ValueError('state roundtrip')
    (a.out/'input.sav').write_bytes(output);(a.out/'skip.bin').write_bytes(image)
    report=dict(base=base,bytes=len(image),sha256=hashlib.sha256(image).hexdigest(),source_state_sha256=hashlib.sha256(raw).hexdigest(),output_state_sha256=hashlib.sha256(output).hexdigest(),symbols=symbols,patches=patches,code_ranges=code,display=m.get('display',False),limits=['Fixed-state diagnostic, no cold boot integration.','A zero region in this capture is not a production lifetime proof.','Display and gameplay acceptance require runtime inspection.'])
    (a.out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
