"""Current source-lock catalogue integration, same production C/test probe."""
import json,re,subprocess
from suite import A,C,I,S,R,D,FLAGS,ENV,SOURCES,canonical,sha,save
from descriptors import generate,verify_generated

def section(source):
 lines=[]
 for line in source.splitlines():
  prefix=line.split('=',1)[0]
  if '='in line and '('not in prefix and re.match(r'^(static )?const ',line):line=line.replace('const ','const __attribute__((section("srconst"))) ',1)
  lines.append(line)
 return '\n'.join(lines)+'\n'

def run_catalog(out,lock):
 descriptors,proof=generate(out/'descriptors',lock);g=out/'catalog';g.mkdir()
 assets=(descriptors/'all65_assets.c').read_text().replace('#include "layer_player.h"','#include "common_player_v2.h"')
 assets=assets.replace('struct slr_pool measured_lfo_pool;','').replace('uint8_t measured_bridge_state_capacity[2048];','')
 assets+='const struct sr_resident_entry catalog_entries[65] = {\n'+',\n'.join('{&technical_songs[%d],&technical_assets[%d],r%d_source_lfo,&measured_source_tables}'%(i,i,i)for i in range(65))+'\n};\n'
 (g/'assets.c').write_text(section(assets))
 assembly=(descriptors/'streams.S').read_text().replace('.section .rodata.source_streams,"a",@progbits','.section srconst,"a",@progbits')
 (g/'streams.S').write_text(assembly+'\n.section .note.GNU-stack,"",@progbits\n')
 flags=FLAGS+['-fno-pie','-no-pie'];sources=[*SOURCES,g/'assets.c',g/'streams.S']
 for i in range(65):
  p=g/f'profile-{i}.c';p.write_text(section((A/f'common-candidate-batch-v4/record-{i}/profile.c').read_text()));sources.append(p)
 objects=[]
 for i,source in enumerate(sources):
  obj=g/f'unit-{i}.o';subprocess.run(flags+['-c',str(source),'-o',str(obj)],env=ENV,check=True);objects.append(obj)
 exe=g/'catalog';subprocess.run(flags+[str(C/'catalog_probe.c'),*[str(p)for p in objects],'-o',str(exe)],env=ENV,check=True)
 run=subprocess.run([str(exe)],env=ENV,text=True,capture_output=True);(out/'catalog.log').write_text(run.stdout+run.stderr)
 if run.returncode:raise RuntimeError((run.returncode,run.stdout,run.stderr))
 rows=[json.loads(line)for line in run.stdout.splitlines()]
 if len(rows)!=66 or rows[-1]!=lock['golden']['catalog_summary']or sha(canonical(rows[:-1]))!=lock['golden']['catalog_rows_canonical_sha256']:raise ValueError('current catalogue differs from frozen production fixture')
 verify_generated(descriptors,lock)
 report=dict(status='PASS_INDEPENDENT_CURRENT_SOURCE_LOCK_ALL65',summary=rows[-1],rows_canonical_sha256=sha(canonical(rows[:-1])),descriptor_proof=proof,limits=['Same source-profile-v2 production/probe; new source-lock orchestrator only.','First onset/start/close per65 registrations with explicit88samples/step synthetic fixture; not full musical playback.','No PS media/BIOS/SSF core/oldFCORE/oldobjects, native SE contention, real Close/IRQ/timing or audio acceptance.'])
 save(out/'catalog.json',report);return report
