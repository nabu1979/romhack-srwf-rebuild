from pathlib import Path
import hashlib,json,math,struct,subprocess,sys
import numpy as np
from scipy.signal import resample_poly
from high_pitch import make_record7_candidate,render_oneshot_pcm,ROOT
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from spu_adpcm import encode_oneshot,decode_playback
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
HERE=Path(__file__).resolve().parent
SOURCE=ROOT/'srwf-recovery/private/toolchain/ssfplay-a28e0d7/niekvlessert-ssfplay_tools-a28e0d7'
CORE=SOURCE/'mednafen/src/ss/scsp.inc'
CORE_SHA='18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243'
def sha(b):return hashlib.sha256(b).hexdigest()
def block(text,start):
    opening=text.index('{',start);depth=1;p=opening+1
    while depth:
        depth+=(text[p]=='{')-(text[p]=='}');p+=1
    return text[start:p]
def oracle():
    source=CORE.read_text();assert sha(CORE.read_bytes())==CORE_SHA
    start=source.index('  if(!s->InLoop)',source.index('void SS_SCSP::RunSample')) if 'void SS_SCSP::RunSample' in source else source.index('  if(!s->InLoop)',source.index('s->WFAllowAccess &= '))
    boundary=block(source,start);after=start+len(boundary)
    # Include the associated else branch, as a second untouched brace block.
    estart=source.index('  else',after);boundary+='\n'+block(source,estart)
    waveform=block(source,source.index('  if(s->WFAllowAccess)',estart+len(block(source,estart))))
    header=r'''// Generated test fixture. Source blocks are extracted unmodified locally; not publication material.
#include <mednafen/mednafen.h>
#include <mednafen/endian.h>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
using namespace Mednafen;
struct Slot { uint16 CurrentAddr=0;uint32 PhaseWhacker=0;bool InLoop=false,LoopSub=false,WFAllowAccess=true;uint16 LoopStart=0,LoopEnd=0;uint8 LoopMode=0;uint32 StartAddr=0,ShortWaveMask=0xffffffff;uint8 WF8Bit=1,SourceControl=0,ModInputX=0,ModInputY=0,ModLevel=0;uint16 SBXOR=0,FreqNum=0;uint8 Octave=0; };
static Slot Slots[32];static uint16 RAM[524288],SoundStack[64];static unsigned GlobalCounter=0;
static int32 GetPLFO(Slot*) {return 0;}
static int16 run(){unsigned slot=0;auto*s=&Slots[slot];uint32 mdata=0;uint16 sample=0;
'''
    footer=r'''
return (int16)sample;}
int main(int argc,char**argv){try{
if(argc!=6)throw std::runtime_error("usage: oracle raw_pcm8_file frame_count source_pitch start_addr count");
std::ifstream in(argv[1],std::ios::binary);if(!in)throw std::runtime_error("open");
auto*s=&Slots[0];s->LoopEnd=std::stoul(argv[2]);unsigned pitch=std::stoul(argv[3]);s->FreqNum=pitch&0x7ff;s->Octave=(pitch>>11)&15;s->StartAddr=std::stoul(argv[4]);
char c;unsigned i=0;while(in.get(c)){unsigned a=s->StartAddr+i++;RAM[a>>1]|=uint16(uint8(c))<<((a&1)?0:8);}
unsigned n=std::stoul(argv[5]);for(i=0;i<n;i++){auto sample=run();unsigned a=(s->LoopSub?~s->CurrentAddr:s->CurrentAddr)&65535;std::cout<<sample<<','<<s->CurrentAddr<<','<<s->PhaseWhacker<<','<<s->InLoop<<','<<s->LoopSub<<','<<s->WFAllowAccess<<'\n';}
return 0;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
'''
    generated=header+boundary+'\n'+waveform+footer
    (HERE/'scsp-waveform-oracle-generated.cpp').write_text(generated)
    command=['c++','-std=c++17','-O2','-fsigned-char','-fwrapv','-fno-fast-math','-DHAVE_CONFIG_H=1','-DMDFN_DISABLE_PICPIE_ERRWARN=1','-DMDFN_DISABLE_NO_OPT_ERRWARN=1','-I'+str(SOURCE.parent/'build/generated'),'-I'+str(SOURCE/'mednafen/include'),str(HERE/'scsp-waveform-oracle-generated.cpp'),'-o',str(HERE/'scsp-waveform-oracle')]
    subprocess.run(command,check=True)
    return dict(core_sha256=CORE_SHA,original_boundary_block_sha256=sha(boundary.encode()),original_waveform_block_sha256=sha(waveform.encode()),compile_command=command)
def metrics(ref,actual):
    e=actual-ref;mse=float(np.mean(e*e));power=float(np.mean(ref*ref))
    return dict(rmse=mse**.5,peak=float(np.max(np.abs(e))),snr_db=None if not mse else 10*math.log10(power/mse))
def compare_alternatives(pcm,source_output,source_increment):
    ref=np.array(source_output,dtype=float);results=[];ratio=.75;ideal_source_spu=source_increment/4
    for method in ('linear','polyphase'):
        count=math.ceil(len(pcm)*ratio)
        if method=='linear':target=np.interp(np.arange(count)/ratio,np.arange(len(pcm)),pcm,right=0)
        else:target=resample_poly(pcm,3,4,window=('kaiser',5.0),padtype='constant')
        rounded=np.rint(target);assert rounded.min()>=-32768 and rounded.max()<=32767
        adpcm,plan=encode_oneshot([int(x)for x in rounded],400000)
        decoded=np.asarray(decode_playback(adpcm,plan['padded_frames']+56),dtype=float)
        pitch=math.floor(ideal_source_spu*ratio+.5)
        render=np.interp(np.arange(len(ref))*pitch/4096,np.arange(len(decoded)),decoded,right=0)
        pre=np.interp(np.arange(len(ref))*pitch/4096,np.arange(len(rounded)),rounded,right=0)
        results.append(dict(method=method,ratio=[3,4],derived_frames=len(rounded),adpcm_bytes=len(adpcm),pitch_register=pitch,pre_adpcm_vs_exact_scsp=metrics(ref,pre),decoded_linear_target_vs_exact_scsp=metrics(ref,render),limits='Target interpolation linear, not PS Gaussian; metrics are not actual playback/listening acceptance'))
    return results

def main():
    raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    adpcm,meta,pcm=make_record7_candidate(raw,driver);t,s,_,_=struct.unpack_from('>4I',raw,7*16);source=raw[t+151832:t+151832+7360]
    (HERE/'record7-key100-source-with-guard.pcm8').write_bytes(source)
    build=oracle();out=subprocess.check_output([str(HERE/'scsp-waveform-oracle'),str(HERE/'record7-key100-source-with-guard.pcm8'),'7359',str(meta['source_pitch_register']),'0',str(len(pcm)+1)],text=True)
    got=[list(map(int,line.split(',')))for line in out.splitlines()]
    src16=[x[0]*256 for x in struct.iter_unpack('b',source)];expected,trace=render_oneshot_pcm(src16,7359,meta['source_pitch_register'])
    want=[[x['sample'],x['address'],x['phase'],int(x['in_loop']),int(x['reverse']),int(x['access'])]for x in trace]
    assert got==want
    # Synthetic LEA-adjacent fractional lookup reads the actual supplied guard,
    # not a zero pad. Cover low/high pitch and stop boundaries.
    synthetic=0
    for frames in (1,2,3,7,28,29):
        synthetic_bytes=bytes((i*53+71)&255 for i in range(frames+1));path=HERE/'synthetic.pcm8';path.write_bytes(synthetic_bytes)
        data=[x[0]*256 for x in struct.iter_unpack('b',synthetic_bytes)]
        for pitch in (0,0x200,0x3ff,0x110a,0x7800):
            ref,tr=render_oneshot_pcm(data,frames,pitch,max_frames=10000)
            result=subprocess.check_output([str(HERE/'scsp-waveform-oracle'),str(path),str(frames),str(pitch),'0',str(len(ref)+1)],text=True)
            actual=[list(map(int,x.split(',')))for x in result.splitlines()]
            expected_rows=[[x['sample'],x['address'],x['phase'],int(x['in_loop']),int(x['reverse']),int(x['access'])]for x in tr]
            assert actual==expected_rows,(frames,pitch)
            synthetic+=len(tr)
    (HERE/'synthetic.pcm8').unlink()
    (HERE/'record7-key100.adpcm').write_bytes(adpcm)
    (HERE/'record7-key100-scsp.pcm16le').write_bytes(struct.pack('<'+'h'*len(pcm),*pcm))
    bank=inspect(raw[t:s]);seqbase=s+struct.unpack_from('>I',raw,s+2)[0];seqend=struct.unpack_from('>I',raw,7*16+8)[0];seq=parse_stream(raw,seqbase+struct.unpack_from('>H',raw,seqbase+4)[0],seqend);plans=plan_loop_carry(seq,bank)
    first=[n for n in plans['first']['notes'] if n['region_id']==13]
    steady=[n for n in plans['loop']['notes'] if n['region_id']==13] if plans['loop'] else []
    high=[n for n in first if n['key']==100];assert len(high)==4 and len(first)==40
    assert all(n['channel']==10 for n in high)
    assert not any(e['type']=='bend' and e['channel']==10 for e in seq['events'])
    assert not any(n['key']==100 for n in steady)
    meta['applicability']=dict(first_high_note_count=4,first_other_note_count=36,steady_high_note_count=0,steady_other_note_count=len(steady),high_note_channel=10,channel_bend_events=0,high_note_event_orders=[n['event_order']for n in high],low_notes_and_original_sample_rewritten=False)
    meta.update(original_core_differential=dict(status='PASS',actual_waveform_and_state_frames=len(got),synthetic_waveform_and_state_frames=synthetic,mismatches=0,**build),alternatives=compare_alternatives(np.asarray(src16[:-1],dtype=float),pcm,meta['source_increment_q14']))
    (HERE/'result.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta,indent=2))
if __name__=='__main__':main()
