#!/usr/bin/env python3
"""Bounded F-specific request trace with guarded cold-boot script cue identification."""
import json,struct,hashlib
from pathlib import Path
P=Path('srwf-work/private');b=(P/'inputs/ps-f/files/SLPS_017.27').read_bytes();digest=hashlib.sha256(b).hexdigest();assert digest=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
def off(a):return a-0x80010000+0x800
def guard(lo,hi):return dict(start=hex(lo),end=hex(hi),sha256=hashlib.sha256(b[off(lo):off(hi)]).hexdigest())
def calls(a):
 word=0xc000000|(a>>2&0x3ffffff)
 return [hex(0x80010000+i-0x800)for i in range(0x800,len(b)-3,4)if struct.unpack_from('<I',b,i)[0]==word]
lookup=list(b[off(0x80127164):off(0x801271b4)]);dispatch=list(struct.unpack_from('<16I',b,off(0x801271b4)))
assert len(lookup)==80 and dispatch[:3]==[0x800543e0,0x800544c8,0x80054a64]
report=dict(status='FIRST_BOOT_TITLE_CUE_UNRESOLVED_NO_ID_SELECTED',executable_sha256=digest,earliest_logical_cue=None,earliest_archive_entry=None,entry_pc=hex(struct.unpack_from('<I',b,16)[0]),proven_request_chain=['80054258 enqueues32bitcommand into control80145820 ring, +149count/+10writepointer','80054398 dispatches highbyte0..15 via801271B4','command0 handler543E0 takes bits16..23 atcontrol+0E, storeslogicalcue +148; IDs>=80coerced0','handler54414..54430 mapslogicalcue via80byte80127164 table, passesmappedindex to55FF0','55FF0 indexes paired8byteentry table pointer80127250 and storesentryoffset/size control+120/+124','command1 handler544C8 handlesloading; command2 handler54A64 waitsVBtransfer thenSeqOpen/Play'],logical_to_load_entry=lookup,dispatch=[hex(v)for v in dispatch],direct_enqueue_call_sites=calls(0x80054258),script_request=dict(entry='0x800e2e20',script_pointer_variable='0x80145410',logical_cue_byte=1,volume_byte=2,loop_mode_byte=3,queue_calls=['0x800e2e84','0x800e2e8c','0x800e2e94','0x800e2ea0','0x800e2eb8']),guarded_regions=dict(queue=guard(0x80054258,0x800542b0),dispatch=guard(0x80054384,0x800543cc),select=guard(0x800543e0,0x80054438),entry_lookup=guard(0x80055ff0,0x8005609c),script_request=guard(0x800e2e20,0x800e2ec4),logical_map=guard(0x80127164,0x801271b4)),unknowns=['No staticproof of earliest runtime script/request ordering fromboot/title; callback dispatch,scriptstate,andloadeddata remain.','Call680F0(0) afteraudioinit is NOT identifiedas BGMscriptinitialization; no cue inferredfromitsdata.','79 direct queuecalls include non-BGM commands and dynamic/table-selectedIDs; addressorder isnotruntimeorder.','Logical28..31 allmap27; archiveindexcannotbe equatedwith menu/song numbering.'],minimal_runtime_measurement=['Observe firstsuccessful command0 selection: record control+148 logicalID and lookup result; do not modifyqueue.','At actualcommand2 play transition verify samecue andSeqOpen/VAB completed, preservingtitle/skipinput context.','Only then select that measured entry/cue for isolated replacement; not all80archiveentries or guessedrecord0.'])

# Finite cold-start embedded script trace, not a scan-based ID guess.
def u8(a):return b[off(a)]
def u32(a):return struct.unpack_from('<I',b,off(a))[0]
def s16(a):return struct.unpack_from('<h',b,off(a))[0]
script_table=u32(0x80010554)
script0=script_table+u32(script_table)
script1=script_table+4+u32(script_table+4)
assert script0==0x8001056f and script1==0x80010568
assert u8(script0)==13 and u8(script0+1)==0 and u8(script0+2)==3
boot_body=script0+3+s16(script0+3)
assert boot_body==0x80016cd1
assert u32(0x80127bc0+0x60*4)==0x800e2ddc
assert u32(0x8012cae0)==0x800e2e20
branch=0x80016d00
assert u8(branch)==18
branch0_target=branch+1+s16(branch+1)
branch1_target=branch+3+s16(branch+3)
assert branch0_target==0x80016d16 and branch1_target==0x80016d05
assert u8(branch0_target)==0xa1 and u8(branch0_target+1)==2
assert u32(0x8012cf44+8)==0x800f5fa8
cue_pc=branch0_target+3
assert u8(cue_pc)==0x60 and u8(cue_pc+1)==0
cue,volume,loop=[u8(cue_pc+i)for i in (2,3,4)]
assert cue==48 and volume==88 and loop==1 and lookup[cue]==44
# gp =80145184; byte +279 =801453fd lies in startup clear range.
gp_branch_stores=[]
for i in range(2048,len(b)-3,4):
 w=struct.unpack_from('<I',b,i)[0]
 if w>>26==40 and (w>>21)&31==28 and w&65535==0x279:
  gp_branch_stores.append(hex(0x80010000+i-2048))
assert gp_branch_stores==['0x800689c0','0x80068a04']
report['status']='COLD_BOOT_SCRIPT_CUE48_IDENTIFIED_RUNTIME_ORDER_NOT_CAPTURED'
report['cold_boot_script_request']=dict(
 logical_cue=cue,load_entry=lookup[cue],volume=volume,loop_mode=loop,
 script_opcode_address=hex(cue_pc),executable_file_offset=hex(off(cue_pc)),
 script_operand_pointer_at_request=hex(cue_pc+1),
 script_pointer_variable='0x80145410',request_function='0x800e2e20',
 select_enqueue_call='0x800e2e8c',select_command=hex(cue<<16),
 script_table=hex(script_table),script0=hex(script0),script1=hex(script1),
 boot_body=hex(boot_body),branch0_target=hex(branch0_target),branch1_target=hex(branch1_target),
 branch_byte='0x801453fd',branch_byte_fresh_boot=0,gp_relative_byte_store_sites=gp_branch_stores,
 trace=[
 '530E4..53104 clears80145308..80169727, including branchbyte801453FD;53164..53168 setsGP80145184.',
 '6722C calls680F0(0); initializer resolves table80010558 entry0 to8001056F.',
 '1056F opcode0D/sub0 setsflags and advances;10571 opcode03 signedrelativejump from10572 to16CD1.',
 '16CD1..16CFF is subsystem initialization/waits, with61/sub0 SEload and60/sub5 queueemptywait, not60/sub0 BGMrequest.',
 '16D00 opcode12 reads branchbyte: coldzero choosesrelativefield16D01(+15hex) ->16D16; branchone chooses16D03(+2)->16D05.',
 '16D16 opcodeA1/sub2 handlerF5FA8 consumes2 operandbytes (returns6002 orD002), so next opcode is16D19.',
 '16D19 opcode60/sub0 dispatchesE2E20 withpointer16D1A; operands48/88/1 queue select00300000,load01000000,play02000001,volume03005858.',
 '16D1E opcode60/sub5 waitsqueueempty;16D23 and16D28 opcode60/sub3 queue04000000, toggling sequence pause/resume aroundA2/sub0 work, NOT permanentstop.'
 ],
 guarded_regions=dict(startup_clear=guard(0x800530e4,0x8005316c),script_initializer=guard(0x800680f0,0x8006813c),
 script_dispatch=guard(0x8006834c,0x800685e8),branch_handler=guard(0x800689cc,0x800689e0),
 script_boot=guard(0x80010558,0x80010574),script_body=guard(boot_body,0x80016d29),
 a1_sub2=guard(0x800f5fa8,0x800f5fe4)),
 limits=[
 'Identifies exact embedded boot-script BGM request, not visually verified title/menu name or public soundtrack track number.',
 'Cold-start branchzero assumes no externally altered save-state/script state; reset/script1 explicitly setsbranchone and takes alternate path.',
 'Two GP-relative byte stores plus nine absolute-immediate53FD stores exist; laterA2/sub3 atF6094 is an explicit alias. Coldpath claim is bounded to examined initialization path, not exhaustive callback/indirect memorywrite exclusion.',
 'Subsystem/CD waits and callbacks were statically inspected in bounded scope; no native execution ordering or successful load/play measured here.',
 'Do not use script-pointer condition in asynchronous command dispatcher: latch at requestE2E20 or select-enqueueE2E8C, then validate lifecycle downstream.',
 'Cue48 alone is broader than this event; prefer conjunction with original scriptoperandpointer16D1A and verified executable hash.'
 ])
report['unknowns']=[x for x in report['unknowns'] if not x.startswith('Call680F0')]
report['cold_boot_script_request']['pause_toggle']=dict(command='0x04000000',handler='0x80054c24',state_live='0x81',state_paused='0x84',pause_wrapper='0x800f9e54',resume_wrapper='0x800fa064',source_sequence_flags='pause clearsbits1and8 setsbit2; resume clearsbit2 setsbits1and8 withoutrewinding pointer',script_toggle_sites=['0x80016d23','0x80016d28'])
report['cold_boot_script_request']['absolute_branch_byte_store_sites']=[hex(0x80010000+i-2048)for i in range(2048,len(b)-3,4)if (struct.unpack_from('<I',b,i)[0]>>26)==40 and (struct.unpack_from('<I',b,i)[0]&65535)==0x53fd]
report['unknowns'].append('Follow-up proves680F0 is the embedded interpreter initializer; exact boot-script cue is documented separately, but firstsuccessful native runtime playback remains uncaptured.')
(P/'psf_first_bgm_trace.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(status=report['status'],logical_cue=cue,load_entry=lookup[cue],script_pc=hex(cue_pc),output=str(P/'psf_first_bgm_trace.json'))))
