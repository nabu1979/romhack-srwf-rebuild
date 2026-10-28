from pathlib import Path
import sys,json,struct,hashlib
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from psf_resident_loader import make_contract,generate
out=ROOT/'srwf-recovery/private/rebuild-baseline';target=(ROOT/'srwf-recovery/private/v006/files/SLPS_017.27').read_bytes();arc=(ROOT/'srwf-recovery/private/v006/files/BGM.BIN').read_bytes()
word=lambda addr:struct.unpack_from('<I',target,addr-0x80010000+0x800)[0]
for ver in ['v006','v007']:
 sy=json.loads((out/(ver+'-symbols.json')).read_text());sc=json.loads((out/(ver+'-sections.json')).read_text());image=(out/(ver+'-FCORE.BIN')).read_bytes();patches=[]
 def patch(addr,dest,link):patches.append((addr,word(addr),(0x0c000000 if link else 0x08000000)|((sy[dest]>>2)&0x3ffffff)))
 for addr,dest in [(0x80054b2c,'srwf_psf_play'),(0x80054afc,'srwf_psf_all_key_off'),(0x80054cc0,'srwf_psf_pause'),(0x80054ca8,'srwf_psf_resume')]+[(x,'srwf_psf_volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'srwf_psf_stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'srwf_psf_close')for x in [0x8005419c,0x800545d8,0x80054de0]]:patch(addr,dest,True)
 for addr,dest in [(0x800fabb0,'srwf_native_tick_tail'),(0x800ff4c0,'srwf_native_alloc_exit')]:patch(addr,dest,False);patches.append((addr+4,word(addr+4),0))
 assert hashlib.sha256(arc).hexdigest()=='f435cc09cc6637578010813159b27dfefdc5fd8ddddf52979bf195a70cff6d5e'
 old=target[0x8010ffcc-0x80010000+0x800:0x8010ffcc-0x80010000+0x800+640];new=arc[:640];idx=14*8+4;assert old[:idx]==new[:idx] and old[idx+4:]==new[idx+4:];patches.append((0x8010ffcc+idx,struct.unpack_from('<I',old,idx)[0],struct.unpack_from('<I',new,idx)[0]))
 t=sc['.text'];c=make_contract(target,image,patches,init_entry=sy['srwf_psf_init'],code_ranges=[(t[3],t[3]+t[5])],zero_ranges=[(sy['__bss_start'],sy['__bss_end'])]);wrapper=generate(c)['exe'];expected='fe84623d896424139b84697485ef9b57c904e04c7084833224f81e6b85e84103' if ver=='v006' else 'a2e1d335100cc9e9e699bab910d0954e30d76d4fa5f1b5566d957c8150705bb2';assert hashlib.sha256(wrapper).hexdigest()==expected
 dest=out/ver;dest.mkdir(exist_ok=True);(dest/'SRWFMOD.EXE').write_bytes(wrapper);(dest/'FCORE.BIN').write_bytes(image);(dest/'build.json').write_text(json.dumps(dict(contract=c,symbols=sy),indent=2));print(ver,'wrapper EXACT',expected)
