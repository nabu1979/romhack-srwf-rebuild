"""Private local extractor for the approved SCSP raw fetch/PLFO oracle.
No network, install, source modification, amplitude envelope or musical gain.
"""
from pathlib import Path
import hashlib
import struct
import subprocess

P=Path(__file__).resolve().parent
ROOT=P.parents[4]
SOURCE=ROOT/'srwf-recovery/private/ss31-reference-recovery/toolchain/niekvlessert-ssfplay_tools-a28e0d7'
CORE=SOURCE/'mednafen/src/ss/scsp.inc'
CORE_SHA='18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243'
RECORD=struct.Struct('<hHIBBBBH')

def sha(data):return hashlib.sha256(data).hexdigest()

def block(text,start):
    opening=text.index('{',start);depth=1;at=opening+1
    while depth:
        if at>=len(text):raise ValueError('unclosed approved source block')
        depth+=(text[at]=='{')-(text[at]=='}');at+=1
    return text[start:at]

def build(out):
    out=Path(out)
    raw=CORE.read_bytes()
    if sha(raw)!=CORE_SHA:raise ValueError('approved SCSP oracle identity differs/unavailable')
    source=raw.decode()
    start=source.index('  if(!s->InLoop)',source.index('s->WFAllowAccess &= '))
    boundary=block(source,start);estart=source.index('  else',start+len(boundary))
    boundary+='\n'+block(source,estart)
    waveform=block(source,source.index('  if(s->WFAllowAccess)',estart+len(block(source,estart))))
    start=source.index('INLINE int SS_SCSP::GetPLFO')
    end=source.index('\n//\n//\n//',source.index('INLINE void SS_SCSP::RunLFO',start))
    methods=source[start:end].replace('INLINE ','')
    header=r'''// Private fixture; extracted approved source blocks remain local.
#include <mednafen/mednafen.h>
#include <mednafen/endian.h>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace Mednafen;
class SS_SCSP { public:
 struct Slot {uint16 CurrentAddr=0;uint32 PhaseWhacker=0;bool InLoop=false,LoopSub=false,WFAllowAccess=true;
 uint16 LoopStart=0,LoopEnd=0;uint8 LoopMode=1;uint32 StartAddr=0,ShortWaveMask=0xffffffff;
 uint8 WF8Bit=1,SourceControl=0,ModInputX=0,ModInputY=0,ModLevel=0;uint16 SBXOR=0,FreqNum=0;uint8 Octave=0;
 uint8 PLFOWaveform=1,PLFOModLevel=7,LFOFreq=31,LFOCounter=0;uint16 LFOTimeCounter=1;bool LFOReset=false;};
 Slot Slots[32];uint16 RAM[524288]={},SoundStack[64]={};unsigned GlobalCounter=0;uint32 LFSR=0;
 int GetPLFO(Slot*);void RunLFO(Slot*);int16 run();
};
'''
    middle='\nint16 SS_SCSP::run(){unsigned slot=0;auto*s=&Slots[slot];uint32 mdata=0;uint16 sample=0;\n'+boundary+'\n'+waveform+'\nRunLFO(s);return (int16)sample;}\n'
    footer=r'''
static void put16(std::ofstream&out,unsigned x){out.put(char(x));out.put(char(x>>8));}
static void put32(std::ofstream&out,unsigned x){put16(out,x);put16(out,x>>16);}
int main(int argc,char**argv){try{
 if(argc!=9)throw std::runtime_error("usage: oracle pcm8 pitches16le loopstart loopend counter timer count output");
 static SS_SCSP core;auto*s=&core.Slots[0];s->LoopStart=std::stoul(argv[3]);s->LoopEnd=std::stoul(argv[4]);s->LFOCounter=std::stoul(argv[5]);s->LFOTimeCounter=std::stoul(argv[6]);
 std::ifstream pcm(argv[1],std::ios::binary),pitches(argv[2],std::ios::binary);std::ofstream out(argv[8],std::ios::binary);
 if(!pcm||!pitches||!out)throw std::runtime_error("file open");
 char c;unsigned a=0;while(pcm.get(c)){if(a>=1048576)throw std::runtime_error("PCM span");core.RAM[a>>1]|=uint16(uint8(c))<<((a&1)?0:8);a++;}
 unsigned count=std::stoul(argv[7]);if(!count||count>400000)throw std::runtime_error("bounded frame count");
 for(unsigned i=0;i<count;i++){char lo,hi;if(!pitches.get(lo)||!pitches.get(hi))throw std::runtime_error("short pitch trajectory");unsigned pitch=uint8(lo)|(uint8(hi)<<8);s->FreqNum=pitch&0x7ff;s->Octave=(pitch>>11)&15;
 int16 v=core.run();put16(out,uint16(v));put16(out,s->CurrentAddr);put32(out,s->PhaseWhacker);out.put(char(s->InLoop));out.put(char(s->LoopSub));out.put(char(s->WFAllowAccess));out.put(char(s->LFOCounter));put16(out,s->LFOTimeCounter);}
 if(pitches.get(c))throw std::runtime_error("extra pitch trajectory");return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
'''
    out.mkdir(parents=True,exist_ok=True)
    cpp=out/'scsp-oracle-private.cpp';exe=out/'scsp-oracle-private'
    cpp.write_text(header+methods+middle+footer)
    cmd=['c++','-std=c++17','-O2','-fsigned-char','-fwrapv','-fno-fast-math',
        '-DHAVE_CONFIG_H=1','-DMDFN_DISABLE_PICPIE_ERRWARN=1','-DMDFN_DISABLE_NO_OPT_ERRWARN=1',
        '-I'+str(SOURCE.parent/'build/generated'),'-I'+str(SOURCE/'mednafen/include'),str(cpp),'-o',str(exe)]
    subprocess.run(cmd,check=True,capture_output=True)
    return exe,dict(core_sha256=CORE_SHA,boundary_block_sha256=sha(boundary.encode()),
        waveform_block_sha256=sha(waveform.encode()),plfo_methods_sha256=sha(methods.encode()),
        fixture_sha256=sha(cpp.read_bytes()),compiler_flags=cmd[1:9],
        scope='Untouched approved core boundary/fetch/PLFO blocks; explicit phase and nominal per-frame source pitch; no envelope/gain/DSP')

def compare(exe,out,name,pcm8,pitches,loop_start,loop_end,counter,timer,expected):
    out=Path(out);pcm=out/(name+'-source-private.pcm8');pitch=out/(name+'-pitch-private.u16le');trace=out/(name+'-oracle-private.trace')
    pcm.write_bytes(pcm8);pitch.write_bytes(struct.pack('<'+'H'*len(pitches),*pitches))
    subprocess.run([str(exe),str(pcm),str(pitch),str(loop_start),str(loop_end),str(counter),str(timer),str(len(pitches)),str(trace)],check=True,capture_output=True)
    raw=trace.read_bytes()
    if len(raw)!=len(expected)*RECORD.size:raise ValueError('SCSP oracle frame count differs')
    for i,(want,got) in enumerate(zip(expected,RECORD.iter_unpack(raw))):
        if tuple(want)!=got:raise ValueError(f'SCSP raw waveform/state oracle mismatch at {name} frame {i}: {want} != {got}')
    return dict(frames=len(expected),mismatches=0,trace_sha256=sha(raw),
        raw_waveform_sha256=sha(b''.join(struct.pack('<h',x[0]) for x in expected)))
