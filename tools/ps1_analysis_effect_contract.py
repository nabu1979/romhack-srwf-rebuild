#!/usr/bin/env python3
"""Read-only original PSF reverb audit. No asset bytes emitted into repo."""
import pathlib,struct,hashlib,json
p=pathlib.Path('srwf-work/private/inputs/ps-f/files/SLPS_017.27');b=p.read_bytes()
expected='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
assert hashlib.sha256(b).hexdigest()==expected
raw=lambda ram:ram-0x80010000+0x800
entries=[]
for i in range(10):
 addr=struct.unpack_from('<I',b,raw(0x8012d4cc)+i*4)[0];entries.append(dict(type=i,base_units8=addr,base_bytes=addr*8,size_bytes=0x80000-addr*8))
guards={}
for name,lo,hi in [('init',0x80053fb0,0x80053fe4),('shutdown',0x800541e0,0x8005420c),('depth_command',0x80054ff4,0x80055018),('flush_mask',0x800fe0b0,0x800fe0d0),('keyon_mask',0x80100304,0x80100380),('mode_copy',0x800fec98,0x800feca8)]:
 guards[name]=dict(ram_start=hex(lo),ram_end=hex(hi),raw_offset=raw(lo),sha256=hashlib.sha256(b[raw(lo):raw(hi)]).hexdigest())
out=dict(status='STATIC_ONLY_NOT_RUNTIME_ALLOCATION_PROOF',executable_sha256=expected,preset_table_ram='0x8012d4cc',presets=entries,guarded_regions=guards,shadow_mask_ram=['0x80150a84','0x80150a86'],tone_mode_mask=4)
pathlib.Path('srwf-work/private/psf_effect_contract.json').write_text(json.dumps(out,indent=2)+'\n')
