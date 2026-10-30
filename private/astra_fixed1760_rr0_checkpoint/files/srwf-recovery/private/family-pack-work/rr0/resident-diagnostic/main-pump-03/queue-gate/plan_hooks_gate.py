"""Authenticate/combine scalar-hook metadata ONLY. Does not emit media/loader bytes."""
from pathlib import Path
import argparse,json,hashlib,struct
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic');ROOT=P.parents[4]
ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,default=P/'main-pump-03/queue-gate/build-compact9');a=ap.parse_args();b=a.build.resolve();m=json.loads((b/'build.json').read_text());sy=m['symbols']
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha((b/'FCORE.BIN').read_bytes())==m['resident_sha256']
for rel,h in m['source_sha256'].items():assert sha((ROOT/rel).read_bytes())==h,rel
original=(ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes();assert sha(original)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
word=lambda address:struct.unpack_from('<I',original,2048+address-0x80010000)[0]
rows=[];native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
calls=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(x,'volume')for x in [0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(x,'stop')for x in [0x80054190,0x800545cc,0x80054dd4]]+[(x,'close')for x in [0x8005419c,0x800545d8,0x80054de0]]
for addr,n in calls:
 pre=0x0c000000|((native[n]>>2)&0x3ffffff);assert word(addr)==pre
 rows.append(dict(address=addr,preimage=pre,replacement=0x0c000000|((sy['srwf_psf_'+n]>>2)&0x3ffffff),symbol='srwf_psf_'+n))
for addr,name,p0,p1 in [(0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)]:
 assert word(addr)==p0 and word(addr+4)==p1
 rows.extend([dict(address=addr,preimage=p0,replacement=0x08000000|((sy[name]>>2)&0x3ffffff),symbol=name),dict(address=addr+4,preimage=p1,replacement=0,symbol='displaced_delay')])
assert len(rows)==19
rows+=m['new_scalar_hooks'];assert len(rows)==35 and len({r['address']for r in rows})==35
for r in rows:
 assert word(r['address'])==r['preimage']
 if'delay'in r:assert word(r['address']+4)==r['delay']
assert word(0x800671b0)==0x24040002
r=dict(status='PASS_SCALAR_PLAN_ONLY_NOT_MEDIA_OR_LOADER',resident_sha256=m['resident_sha256'],descriptor_records=m['descriptor_records'],technical_mapping={'ps_archive_entry':7,'ss_record':9,'soundtest_no':16,'not_formal_mapping':True},scalar_patches=rows,scalar_count=35,future_loader_owned_setmem8={'address':0x800671b0,'preimage':0x24040002,'replacement':0x24040008},future_total_scalar_count=36,index_words=160,index_source=sy['measured_index_table_reservation'],init_entry=sy['srwf_psf_init'],code_ranges=m['code_ranges'],zero_ranges=m['zero_ranges'],limits=['No archive/index binding/loader/disc/core bytes emitted or original edited','Root approval and exact media/readback/loader test still required','Actual normal menu pending-Open retry behavior is a separate runtime gate'])
(b/'hook-plan.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r['scalar_count'],r['future_total_scalar_count'])
