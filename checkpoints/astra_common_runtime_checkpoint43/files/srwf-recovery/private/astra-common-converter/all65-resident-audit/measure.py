"""Private size/link audit. Not a ready-to-install all-song runtime.
Actual 65 stream sets and 64 profiles are compiled; absent profile9 stays absent.
"""
from pathlib import Path
import hashlib,json,os,struct,subprocess,sys
P=Path(__file__).resolve().parent;ROOT=P.parents[3];G=P/'generated';G.mkdir(exist_ok=True);O=G/'obj';O.mkdir(exist_ok=True)
BATCH=P.parent/'common-candidate-batch-v3';D=ROOT/'srwf-code-recovery/driver';BASE=ROOT/'srwf-recovery/private/rebuild-baseline';MULTI=ROOT/'srwf-recovery/private/timer-multi-profile-candidate';ROUTE=ROOT/'srwf-recovery/private/timer-song-route';PLAYER=ROOT/'srwf-recovery/private/timer-layer-player-workspace';STRICT=ROOT/'srwf-recovery/private/timer-layer-strict-policy';RUNTIME=ROOT/'srwf-recovery/private/timer-layer-runtime-adapter';Z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
LFO=P.parent/'runtime_lfo';LOW=P.parent/'lfo';BRIDGE=P.parent/'runtime_lfo_bridge'
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from layer_score import decode
source=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files';bgm=(source/'BGM.BIN').read_bytes();driver=(source/'SDDRVS.TSK').read_bytes()
assert hashlib.sha256(bgm).hexdigest()=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
assert hashlib.sha256(driver).hexdigest()=='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
def fmt(a):return '{'+','.join(fmt(x)if isinstance(x,(list,tuple))else str(x)for x in a)+'}'
def arr(t,n,a,storage='const '):return storage+t+' '+n+'='+fmt(a)+';\n'
def elf_sections(data):
 assert data[:7]==b'\x7fELF\x01\x01\x01';shoff=struct.unpack_from('<I',data,32)[0];ents,n,ss=struct.unpack_from('<HHH',data,46);rows=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)];s=rows[ss];strings=data[s[4]:s[4]+s[5]]
 return {strings[r[0]:].split(b'\0')[0].decode():r for r in rows}
def symbols(path):return {s.split()[2]:int(s.split()[0],16)for s in subprocess.check_output(['nm','-n',str(path)],text=True).splitlines()if len(s.split())==3}
def incbin(sym,path,offset=None,size=None):
 tail=''if offset is None else f',{offset},{size}'
 return f'.balign 4\n.global {sym}\n.type {sym},@object\n{sym}:\n.incbin "{path}"{tail}\n.size {sym},.-{sym}\n'
s='#include "layer_player.h"\n#include "lfo_runtime.h"\n#include "source_pitch.h"\n#include "source_metadata.h"\n'
s+='_Static_assert(sizeof(struct slm_region)==16,"source-sidecar exact ABI");\n'
s+='const uint32_t measured_abi_sizes[]={sizeof(struct sr_song),sizeof(struct lp_assets),sizeof(struct sfl_region),sizeof(struct sln_region),sizeof(struct slc_silent),sizeof(struct srwf_source_tempo),sizeof(struct srwf_source_tempo_segment),sizeof(struct slp_region),sizeof(struct slp_keyfit),sizeof(struct slp_bend),sizeof(struct slp_profile),sizeof(struct slr_pool),sizeof(struct slm_region)};\n'
asm='.section .rodata.source_streams,"a",@progbits\n';songrows=[];assetrows=[];rows=[];profiles=[];total_streams=0;regions_total=0;silent_total=0;tempo_total=0;mapping_actual=0;mapping_reserved=0
for rec in range(65):
 q=f'r{rec}';folder=BATCH/f'record-{rec}';pl=json.loads((folder/'shared-plans.json').read_text());regions=pl['first']['regions'];regions_total+=len(regions);prof=json.loads((folder/'stream-profile.json').read_text());ins=json.loads((folder/'instruments.json').read_text());disabled=json.loads((folder/'disabled-lfo-proofs.json').read_text())if(folder/'disabled-lfo-proofs.json').exists()else{};files={};phase={}
 for name in ('first','steady'):
  f=folder/(name+'.sfsc');groups=folder/(name+'.groups')
  if not f.exists():phase[name]=(0,0,0,0,0,0);continue
  data=f.read_bytes();gb=groups.read_bytes();total_streams+=len(data)+len(gb)
  for path,sym in [(f,q+'_'+name),(groups,q+'_'+name+'_groups')]:
   if path.stat().st_size:asm+=incbin(sym,path.resolve());s+=f'extern const uint8_t {sym}[{path.stat().st_size}];\n'
   files[path.name]=dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
  sil=json.loads((folder/(name+'-silent.json')).read_text());silent_total+=len(sil)
  if sil:s+=arr('struct slc_silent',q+'_'+name+'_silent[]',[[e[k]for k in ['before_event_index','tick','duration','channel','key']]for e in sil])
  phase[name]=(q+'_'+name,len(data),q+'_'+name+'_groups'if gb else 0,len(gb),q+'_'+name+'_silent'if sil else 0,len(sil))
 s+=arr('struct sfl_region',q+'_regions[]',[[r['source_program'],r['sample_id']]for r in regions])
 mp=folder/'native-mapping.json'
 if mp.exists():
  mapping=json.loads(mp.read_text());assert len(mapping)==len(regions);mapping_actual+=len(regions)
  s+=arr('struct sln_region',q+'_mapping[]',[[r['source_program'],r['sample_id'],r['key_low'],r['key_high'],mapping[i]]for i,r in enumerate(regions)])
 else:
  mapping_reserved+=len(regions);s+=f'const unsigned char missing_mapping_{rec}_capacity[sizeof(struct sln_region)*{len(regions)}]={{0}};\n'
 t,start,end,_=struct.unpack_from('>4I',bgm,rec*16);tone=bgm[t:start];b=start+struct.unpack_from('>I',bgm,start+2)[0];ppqn,nt,normal,loop=struct.unpack_from('>4H',bgm,b);segments=list(struct.iter_unpack('>II',bgm[b+8:b+normal]));assert nt==len(segments)and 0<ppqn and(loop-8)%8==0;tempo_total+=len(segments)
 s+=arr('struct srwf_source_tempo_segment',q+'_segments[]',segments)
 inc=512000//(segments[0][1]//ppqn);assert 0<inc<65536
 s+=f'const struct srwf_source_tempo {q}_tempo={{{q}_segments,{len(segments)},{ppqn},{(loop-8)//8},0,{segments[0][0]<<8},{inc}}};\n'
 sidecar=BRIDGE/'generated'/f'record-{rec}.bin';assert sidecar.stat().st_size==16*len(regions)
 asm+=incbin(q+'_source_lfo',sidecar.resolve());s+=f'extern const struct slm_region {q}_source_lfo[{len(regions)}];\n'
 files['source-lfo-sidecar']=dict(bytes=sidecar.stat().st_size,sha256=hashlib.sha256(sidecar.read_bytes()).hexdigest())
 ready=(folder/'profile.c').exists()
 if ready:
  profiles.append(folder/'profile.c');s+=f'extern const struct slp_profile record{rec}_profile;\n'
  index=len(songrows);first=phase['first'];steady=phase['steady'];decoded=decode((folder/'first.sfsc').read_bytes(),profile=prof)[1];silent=json.loads((folder/'first-silent.json').read_text());initial_tick=min([e['tick']for e in decoded[:1]]+[e['tick']for e in silent[:1]])if(decoded or silent)else struct.unpack_from('<I',(folder/'first.sfsc').read_bytes(),20)[0]
  songrows.append('{'+f'{rec},SR_LAYER_V2,{prof["program_count"]},{prof["sample_count"]},{first[0]},{first[1]},&record{rec}_profile,{q}_regions,{len(regions)}'+'}')
  assetrows.append('{'+f'&technical_songs[{index}],{steady[0]},{steady[1]},{first[2]},{steady[2]},{first[3]},{steady[3]},{first[4]},{steady[4]},{first[5]},{steady[5]},&{q}_tempo,{q}_mapping,{len(regions)},{initial_tick<<8}'+'}')
 else:
  # Capacity only; no fake profile or ready route. Actual missing9 streams,
  # region table, source sidecar, tempo and mapping-capacity are still counted.
  s+=f'const unsigned char missing_descriptor_{rec}_capacity[sizeof(struct sr_song)+sizeof(struct lp_assets)]={{0}};\n'
 rows.append(dict(record=rec,regions=len(regions),profile_present=ready,mapping_present=mp.exists(),staged_vh_present=(folder/'staged.vh').exists(),stream_files=files,tempo_segments=len(segments),silent_entries=phase['first'][5]+phase['steady'][5],lfo_region_bytes=16*len(regions)))
s+='static const struct sr_song technical_songs[64]={'+','.join(songrows)+'};\nconst struct sr_bank technical_bank={technical_songs,64};\nstatic const struct lp_assets technical_assets[64]={'+','.join(assetrows)+'};\n'
s+='const struct lp_assets *technical_assets_for(const struct sr_song *song){unsigned i;for(i=0;i<64;i++)if(song==technical_songs+i)return technical_assets+i;return 0;}\nint technical_assets_init(void){return 0;}\n'
s+='struct slr_pool measured_lfo_pool;\n/* Explicit bridge-state reserve only, replaced by exact ABI when available. */\nuint8_t measured_bridge_state_capacity[2048];\n'
asm+=incbin('source_packed_octave',source/'SDDRVS.TSK',0x3c34,192)+incbin('source_fns',source/'SDDRVS.TSK',0x3cf4,1536)
s+='extern const uint8_t source_packed_octave[192],source_fns[1536];\nconst struct srp_tables measured_source_tables={source_packed_octave,source_fns,192,1536};\n'
(G/'all65_assets.c').write_text(s);(G/'streams.S').write_text(asm)
flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division']+['-I'+str(x)for x in [BASE/'driver',D,ROUTE,PLAYER,STRICT,RUNTIME,LFO,LOW,BRIDGE]]
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(G/'zig-cache'))
objects=[];newreports=[]
for n,sourcepath in enumerate([G/'streams.S',G/'all65_assets.c',*profiles,LFO/'source_pitch.c',LFO/'lfo_runtime.c',LOW/'scsp_lfo.c',BRIDGE/'source_metadata.c']):
 obj=O/(f'{n:02d}_'+sourcepath.parent.name+'_'+sourcepath.stem+'.o');subprocess.run([str(Z),'cc',*flags,'-c',str(sourcepath),'-o',str(obj)],env=env,check=True);objects.append(obj)
 sections=elf_sections(obj.read_bytes());newreports.append(dict(source=str(sourcepath.relative_to(ROOT)),source_sha256=hashlib.sha256(sourcepath.read_bytes()).hexdigest(),object=str(obj.relative_to(P)),sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),allocated_section_bytes=sum(v[5]for v in sections.values()if v[2]&2),sections={k:v[5]for k,v in sections.items()if v[2]&2}))
# Reuse fixed compiled baseline runtime objects, excluding both old profile and
# old song assets. This links for size only; extended profiles are not accepted
# by the unmodified runtime and no patched media is emitted.
names=['layer_player','layer_runtime','layer_strict','play_gp_shim','song_route','srwf_freestanding','srwf_layer_clock','srwf_layer_native','srwf_layer_profile','srwf_layer_profile_native','srwf_layer_stream','srwf_native_alloc_exit','srwf_native_tick_tail','srwf_native_voice_fade','srwf_owned_voice','srwf_psf_critical','srwf_psf_entry_multi','srwf_release_tail','srwf_score_stream','srwf_source_tempo','srwf_stream_player','srwf_voice_lease','srwf_voice_shadow']
oldobjects=[MULTI/'obj'/(x+'.o')for x in names];baseline=[dict(path=str(x.relative_to(ROOT)),sha256=hashlib.sha256(x.read_bytes()).hexdigest())for x in oldobjects]
elf=G/'size-only-resident.elf';subprocess.run([str(Z),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(BASE/'driver/link/resident.ld'),*[str(x)for x in oldobjects+objects],'-o',str(elf)],env=env,check=True)
assert not subprocess.check_output(['nm','-u',str(elf)]).strip();data=elf.read_bytes();sections=elf_sections(data);syms=symbols(elf);alloc=[r for r in sections.values()if r[2]&2 and r[5]];end=max(r[3]+r[5]for r in alloc);length=(end-0x80200000+2047)&~2047
# Read compiler-emitted sizeof constants, including the actual 32-bit ABI.
r=next(r for r in alloc if r[3]<=syms['measured_abi_sizes']<r[3]+r[5]);off=r[4]+syms['measured_abi_sizes']-r[3];sizes=struct.unpack_from('<13I',data,off);abi=dict(zip(['sr_song','lp_assets','sfl_region','sln_region','slc_silent','source_tempo','tempo_segment','slp_region','slp_keyfit','slp_bend','slp_profile','slr_pool','slm_region'],sizes))
result=dict(scope='Exact MIPS-I object/link size audit, NOT installed or executable readiness. 65 stream sets,64 actual profiles/mappings;missing9 is not invented or published.',records=rows,raw_sfsc_and_groups_bytes=total_streams,regions=regions_total,tempo_segments=tempo_total,silent_entries=silent_total,actual_mapping_regions=mapping_actual,missing_mapping_capacity_regions=mapping_reserved,exact_source_lfo_sidecar_bytes=16*regions_total,source_pitch_tables_bytes=1728,compiler_abi_bytes=abi,profile_missing=[9],native_vab_count=sum(r['staged_vh_present']for r in rows),linked=dict(sha256=hashlib.sha256(data).hexdigest(),base='0x80200000',image_end=hex(0x80200000+length),bss_end=hex(syms['__bss_end']),sector_padded_bytes=length,free_under_4mib_loader_cap=0x400000-length,free_under_additional6mib_ram=0x600000-length,sections={k:dict(address=hex(v[3]),bytes=v[5])for k,v in sections.items()if k in ['.text','.rodata','.data','.got','.bss']},undefined_symbols=[]),new_objects=newreports,baseline_objects=baseline,remaining_estimates=dict(bridge_state_capacity_reserved=2048,bridge_code_not_yet_linked=True,native_calculated_api_replacement_not_yet_linked=True,missing_profile9_bytes_not_counted=True),limits=['No all-song correspondence, archive rebuild, media or GUI.','No VAB/sample bytes are resident in this audit; native per-cue sample loading remains.','Init function uses build-derived constant tempo snapshots; this is size-only, not runtime validation.','Candidate extended profiles require new runtime; original baseline verifier is not asserted to accept them.','Exact source_metadata.h16-byte ABI and parent-generated65sidecars are included; playback bridge remains unlinked.'])
result['source_metadata_header_sha256']=hashlib.sha256((BRIDGE/'source_metadata.h').read_bytes()).hexdigest()
result['source_metadata_generation_report_sha256']=hashlib.sha256((BRIDGE/'generation-report.json').read_bytes()).hexdigest()
result['linked']['profile_rodata_bytes']=sum(r['sections'].get('.rodata',0)for r in newreports if r['source'].endswith('/profile.c'))
result['compiler_warnings']='Existing ZigMIPS-I experimental and mixed abicalls/nonabicalls warnings retained in generated/measurement.log; size link is not ABI execution acceptance.'
(P/'measurement.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ['raw_sfsc_and_groups_bytes','regions','tempo_segments','silent_entries','actual_mapping_regions','missing_mapping_capacity_regions','exact_source_lfo_sidecar_bytes','compiler_abi_bytes','native_vab_count','linked']},indent=2))
