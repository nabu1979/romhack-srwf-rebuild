#!/usr/bin/env python3
"""Private isolated source-driver SSF image from verified user media.
Driver and asset bytes are copied unchanged into private output. The host queue is reconstructed
from statically verified executable paths. Not a full game-state capture.
"""
import argparse,hashlib,json,struct,zlib,subprocess
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def command(op,*parameters):
 if len(parameters)>14:raise ValueError('queue command overflow')
 return bytes([op,0,*parameters])+bytes(14-len(parameters))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--common-se0',action='store_true');ap.add_argument('--record',type=int,choices=[3,5,10,16,36],required=True);ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--harness',type=Path);ap.add_argument('--seconds',type=int,default=20);args=ap.parse_args();
 if not 1<=args.seconds<=60:raise ValueError('bounded duration required')
 inp=args.inputs;raw=(inp/'BGM.BIN').read_bytes();record=args.record
 if sha(raw)!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 if 'private' not in args.output.parts or args.output.exists():raise ValueError('fresh private output required')
 driver=(inp/'SDDRVS.TSK').read_bytes();exe=(inp/'0').read_bytes()
 if sha(exe)!='a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409':raise ValueError('original host identity')
 if sha(driver)!='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8':raise ValueError('driver mismatch')
 if struct.unpack_from('>II',driver)!=(0xa000,0x1000):raise ValueError('reset vectors')
 a,b,c,d=struct.unpack_from('>4I',raw,record*16);ram=bytearray(524288);ram[:len(driver)]=driver
 # Actual game map table: file0xAE0CC, length0xF0 from initialization0x1CA0..1CAA.
 mapdata=bytearray(exe[0xae0cc:0xae0cc+0xf0]);expected=[(0x0000b000,0x30000),(0x0103b000,0x4600),(0x0203f600,0x22000),(0x10061600,0x2000),(0x11063600,0x4300),(0x12067900,0x700),(0x30068000,0x10040),(0x20078040,0x540)]
 if list(struct.iter_unpack('>II',mapdata[:64]))!=expected or mapdata[64]!=255:raise ValueError('original game map differs')
 copies=[('tone_bank0',0xb000,raw[a:b],0x30000),('sequence_bank1',0x63600,raw[b:c],0x4300),('dsp_program0',0x78040,raw[c:d],0x540)]
 if args.common_se0:
  se=(inp/'SE.BIN').read_bytes()
  if sha(se)!='d24e030e15859e99f733d3926789aeeb3c03ccb1bc34234c4a00153b9bdfb5e5':raise ValueError('common SE source identity')
  sa,sb,sc=struct.unpack_from('>3I',se)
  copies.extend([('common_se_tone_bank2',0x3f600,se[sa:sb],0x22000),('common_se_sequence_bank0',0x61600,se[sb:sc],0x2000)])
 for name,address,data,cap in copies:
  if len(data)>cap:raise ValueError(f'{name} exceeds actual map allocation')
  ram[address:address+len(data)]=data
 # Preloaded image state: these are the exact active flags set by original host
 # at0x24C0,2520,2528,2570. Putting them in source map means08 copies them.
 loaded_entries=[0,4,6,7]+([2,3] if args.common_se0 else [])
 for idx in loaded_entries:mapdata[idx*8+4]|=128
 ram[0xa000:0xa000+len(mapdata)]=mapdata
 commands=[command(8,0),command(0x83,0),command(0x87,2 if args.common_se0 else 0,0)]+[command(0x88,i,0xe0) for i in range(5)]
 assert len(commands)==8 and all(len(c)==16 for c in commands)
 ram[0x700:0x780]=b''.join(commands)
 start=command(1,0,1,0,7)
 payload=struct.pack('<I',0)+ram;compressed=zlib.compress(payload,9);ssf=b'PSF\x11'+struct.pack('<III',0,len(compressed),zlib.crc32(compressed)&0xffffffff)+compressed+b'[TAG]title=Private isolated SRWF technical cue driver reference\nlength=1:00.000\nfade=0\n'
 out=args.output;out.mkdir(parents=True,exist_ok=True)
 files={'initial_batches.ssf':ssf,'initial_image.bin':ram,'start_command.bin':start}
 for name,data in files.items():(out/name).write_bytes(data)
 meta=dict(source_se_sha256=sha(se) if args.common_se0 else None,status='ISOLATED_SOURCE_DRIVER_REFERENCE_NOT_FULL_GAME_CAPTURE',common_se0_loaded=args.common_se0,final_valid_mixer_bank=2 if args.common_se0 else 0,archive_record=record,driver_sha256=sha(driver),executable_sha256=sha(exe),bgm_sha256=sha(raw),reset_sp=0xa000,reset_pc=0x1000,ram_bytes=524288,runtime_sequence_bank=1,bank_song=0,control=0,priority=7,source_map_offset=0xa000,active_map_offset=0x500,commands_initial=[dict(slot=i,address=0x700+16*i,hex=cmd.hex()) for i,cmd in enumerate(commands)],start_command=dict(address=0x700,hex=start.hex(),precondition='all eight queue header BE16 values at0x700+i*16 arezero; driver active andDSP init settled; host injects parametersfirst andheaderlast'),loaded_flags=dict((hex(0x504+idx*8),128) for idx in loaded_entries),loaded_flags_preseeded='original host writes represented in source map so command08 copies them toactive map; notrawasset modification',copies=[dict(name=n,address=x,bytes=len(v),sha256=sha(v),map_capacity=cap) for n,x,v,cap in copies],known_differences=[('CommonSErecord0 tonebank2+seqbank0 loaded; contextualtonebank1/seqbank2 absent. Finalvalid mixerbank2 thenall5 original88overrides. Actual gamecontext/commonSE0presence remains profile choice.' if args.common_se0 else 'No SFX tonebanks1/2 or sequences0/2 loaded; original host loops87(bank0..4) may select another loaded bank mixer. This image selects bank0 mixer only then performsall5 original88overrides.'),'Command timing is boundedhostwait injection, not full SH2gameframe timing.','Originaldriver and tone/sequence/DSP bytes unmodified; executable was inspected but notrun.','Reference output is approved emulator rendering, not hardware or fullgamecapture.'],outputs={name:dict(size=len(data),sha256=sha(data)) for name,data in files.items()},evidence=dict(load_assets='SH2file0x242c..25c0',start='SH2file0x144b6..144c6 selectsbank1 exceptarchive60;0x1f0e..1f1a control0,song0,priority7',queue='M68K0x10e8..111a eight16Brecords;parameters+2,headerclearedafterdispatch',boot='M68K0x3a88 hardwareonlyreset;0x3bd8 workclear0x7000+, queue0x700preserved',mapcopy='M68K0x18fe..19a2 copiesfrom0xA000→0x500;preloadedflagspreserved'))
 (out/'contract.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta['outputs']))
 if args.harness:
  plan=out/'positive-plan.bin';plan.write_bytes(build_plan(out,probe=True))
  subprocess.run([str(args.harness),str(out/'initial_batches.ssf'),str(plan),str(out/'reference.wav'),str(out/'harness.json'),str(args.seconds)],check=True)


def build_plan(root, dry=False, probe=False):
    contract=json.loads((root/'contract.json').read_text())
    ram=(root/'initial_image.bin').read_bytes()
    if len(ram)!=524288: raise ValueError('RAM size')
    dsp=next(x for x in contract['copies'] if x['name']=='dsp_program0')
    fx=ram[dsp['address']:dsp['address']+dsp['bytes']]
    if len(fx)!=0x540: raise ValueError('DSP format')
    records=[]; seen=set()
    def add(kind,addr,data=b''):
        if kind==3:
            if addr in seen:return
            seen.add(addr)
        records.append(struct.pack('<III',kind,addr,len(data))+data)
    add(5,0x8832) # Source driver DSP request countdown high byte.
    # Positive barrier: all uploaded coefficients, addresses, instructions.
    for source,base,count in [(0x40,0x100700,64),(0xc0,0x100780,32),(0x140,0x100800,512)]:
        for i in range(count): add(7,base+2*i,fx[source+2*i:source+2*i+2])
    # Command88 overwrites returns0..4; return5 retains the selected bank's
    # original mixer0 sixth byte (bank0 alone, or bank2 with common SE0).
    tone_name='common_se_tone_bank2' if contract['common_se0_loaded'] else 'tone_bank0'
    if contract['final_valid_mixer_bank'] != (2 if contract['common_se0_loaded'] else 0):raise ValueError('mixer profile differs')
    tone=next(x for x in contract['copies'] if x['name']==tone_name)
    base=tone['address'];mix=struct.unpack_from('>H',ram,base)[0]
    if not 8<=mix or mix+18>tone['bytes']:raise ValueError('original mixer table bounds')
    final_return5=ram[base+mix+5]
    for i,value in enumerate([0xe0,0xe0,0xe0,0xe0,0xe0,final_return5]):add(7,0x100016+32*i,struct.pack('>H',value))
    for addr in [0x8832,0x7f0]+list(range(0x700,0x780,16))+list(range(0x7c0,0x7e0,2)):
        add(3,addr)
    for addr in list(range(0x100700,0x100800,2))+list(range(0x100800,0x100c00,2)):
        add(3,addr)
    for i in range(32):
        add(3,0x803a+i*64)
        if i<16:add(3,0x100016+i*32)
        if probe:
            for off in range(0,0x18,2):add(3,0x100000+i*32+off)
            for off in [2,6,0x3a]:add(3,0x8000+i*64+off)
    if dry:
        for i in range(16):add(6,0x100016+i*32)
    cmd=(root/'start_command.bin').read_bytes()
    if len(cmd)!=16 or cmd.hex()!=contract['start_command']['hex']:raise ValueError('start command mismatch')
    add(2,contract['start_command']['address'],cmd)
    if len(records)>2048:raise ValueError('record limit')
    return b'SRHP'+struct.pack('<II',1,len(records))+b''.join(records)

if __name__=='__main__':main()
