"""Private pinned SPU decoder/release/Gaussian arithmetic; no shared-code edit."""
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import numpy as np

P=Path(__file__).resolve().parent;ROOT=P.parents[5]
SOURCE=ROOT/'srwf-recovery/private/family-pack-work/rr0/private-official-source/spu.cpp'
SOURCE_SHA='275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d'
FILTERS=((0,0),(60,0),(115,-52),(98,-55),(122,-60))+((0,0),)*11

def sha(x):return hashlib.sha256(x).hexdigest()
def require(x,msg):
    if not x:raise ValueError(msg)
def block(text,start):
    at=text.index('{',start);depth=1;end=at+1
    while depth:
        require(end<len(text),'unclosed pinned source block')
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]
def original():
    blob=SOURCE.read_bytes();require(sha(blob)==SOURCE_SHA,'pinned SPU source identity')
    return blob.decode()
def clamp16(x):return max(-32768,min(32767,x))
def decode_block(data,history=(0,0)):
    require(isinstance(data,bytes) and len(data)==16,'16-byte ADPCM block')
    require(len(history)==2 and all(type(x)is int and -32768<=x<=32767 for x in history),'decoder history')
    shift=data[0]&15;shift=9 if shift>12 else shift
    positive,negative=FILTERS[data[0]>>4];last,older=history;out=[]
    for packed in data[2:]:
        for q in (packed&15,packed>>4):
            q=q if q<8 else q-16
            # Pinned DecodeBlock shifts each predictor product separately.
            # This intentionally differs from the shared encoder-model decoder.
            value=clamp16((q<<(12-shift))+((last*positive)>>6)+((older*negative)>>6))
            out.append(value);older,last=last,value
    return out,(last,older)
def decode_oneshot(data,frames):
    require(isinstance(data,bytes) and bool(data) and len(data)%16==0,'ADPCM stream geometry')
    require(type(frames)is int and 0<=frames<=1000000,'bounded decode length')
    require(data[-16:]==bytes([0,1])+bytes(14),'terminal zero/end/no-repeat block')
    require(all(data[i+1]==0 for i in range(0,len(data)-16,16)),'unexpected loop/early-end flag')
    history=(0,0);out=[]
    for i in range(0,len(data),16):
        samples,history=decode_block(data[i:i+16],history);out.extend(samples)
    if len(out)<frames:out.extend([0]*(frames-len(out)))
    return out[:frames]
def build_oracle(out):
    source=original();decode=block(source,source.index('void SPU::Voice::DecodeBlock'))
    envelope=block(source,source.index('struct VolumeEnvelope'))+';'
    reset=block(source,source.index('void SPU::VolumeEnvelope::Reset'))
    tick=block(source,source.index('ALWAYS_INLINE_RELEASE bool SPU::VolumeEnvelope::Tick'))
    getshift=block(source,source.index('  ALWAYS_INLINE u8 GetShift() const'))
    header=r'''// Private fixture; pinned function bodies below are unmodified.
#include <array>
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#define ALWAYS_INLINE
#define ALWAYS_INLINE_RELEASE
using u8=uint8_t;using s8=int8_t;using u16=uint16_t;using s16=int16_t;using u32=uint32_t;using s32=int32_t;
static u16 ZeroExtend16(u8 x){return x;}static s16 Truncate16(s32 x){return static_cast<s16>(x);}static s32 Clamp16(s32 x){return std::clamp<s32>(x,-32768,32767);}
static constexpr unsigned NUM_SAMPLES_FROM_LAST_ADPCM_BLOCK=3,NUM_SAMPLES_PER_ADPCM_BLOCK=28;
struct ADPCMBlock {struct {u8 shift,filter;}shift_filter;struct{u8 bits;}flags;std::array<u8,14>data;
'''
    middle='\n'+getshift+'\n u8 GetFilter()const{return shift_filter.filter;}\n};\nclass SPU {public:\n'+envelope+r'''
 struct Voice {std::array<s16,31>current_block_samples={};std::array<s16,2>adpcm_last_samples={};struct{u8 bits;}current_block_flags={};void DecodeBlock(const ADPCMBlock&);};
};
'''
    footer=r'''
static void put16(std::ofstream&out,unsigned x){out.put(char(x));out.put(char(x>>8));}
int main(int argc,char**argv){try{
 if(argc==2&&std::string(argv[1])=="--release"){
 SPU::VolumeEnvelope e;e.Reset(48,124,true,true,false);s16 level=32767;unsigned frames=0;
 while(level>0&&frames<1000000){e.Tick(level);frames++;}
 std::cout<<"{\"release_ticks\":"<<frames<<",\"final_level\":"<<level<<"}\n";return level?1:0;}
 if(argc!=3&&argc!=5)throw std::runtime_error("usage: oracle blocks output [last older]");
 std::ifstream in(argv[1],std::ios::binary);std::ofstream out(argv[2],std::ios::binary);if(!in||!out)throw std::runtime_error("file open");
 SPU::Voice voice;if(argc==5){voice.adpcm_last_samples[0]=std::stoi(argv[3]);voice.adpcm_last_samples[1]=std::stoi(argv[4]);}
 unsigned count=0;char bytes[16];while(in.read(bytes,16)){
 ADPCMBlock b;b.shift_filter.shift=u8(bytes[0])&15;b.shift_filter.filter=u8(bytes[0])>>4;b.flags.bits=u8(bytes[1]);for(unsigned i=0;i<14;i++)b.data[i]=u8(bytes[i+2]);voice.DecodeBlock(b);
 for(unsigned i=3;i<31;i++)put16(out,u16(voice.current_block_samples[i]));count++;}
 if(in.gcount())throw std::runtime_error("partial block");if(!count||count>20000)throw std::runtime_error("bounded block count");return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
'''
    out=Path(out);out.mkdir(parents=True,exist_ok=True);cpp=out/'spu-decode-release-private.cpp';exe=out/'spu-decode-release-private'
    cpp.write_text(header+middle+decode+'\n'+reset+'\n'+tick+'\n'+footer)
    cmd=['c++','-std=c++17','-O2','-fwrapv','-fno-fast-math',str(cpp),'-o',str(exe)]
    subprocess.run(cmd,check=True,capture_output=True)
    release=json.loads(subprocess.check_output([str(exe),'--release'],text=True))
    require(release==dict(release_ticks=22264,final_level=0),'pinned native exponential rate12 release extent')
    return exe,dict(source_sha256=SOURCE_SHA,decode_block_sha256=sha(decode.encode()),
        release_reset_sha256=sha(reset.encode()),release_tick_sha256=sha(tick.encode()),
        getshift_sha256=sha(getshift.encode()),fixture_sha256=sha(cpp.read_bytes()),
        compiler_flags=cmd[1:5],native_release=release,
        scope='Unmodified pinned DecodeBlock and VolumeEnvelope Reset/Tick bodies; fixture supplies declared data structure fields')
def compare_decoder(exe,out,name,data,expected,history=(0,0)):
    out=Path(out);inp=out/(name+'-encoded-private.adpcm');dst=out/(name+'-decoded-private.pcm16le');inp.write_bytes(data)
    subprocess.run([str(exe),str(inp),str(dst),str(history[0]),str(history[1])],check=True,capture_output=True)
    raw=dst.read_bytes();values=list(struct.unpack('<'+'h'*(len(raw)//2),raw))
    require(values==list(expected),'exact pinned DecodeBlock differential mismatch: '+name)
    return dict(frames=len(values),mismatches=0,decoded_pcm_sha256=sha(raw))
def gaussian(decoded,frames,pitch=1760):
    require(type(pitch)is int and 1<=pitch<=16383,'SPU pitch range')
    require(type(frames)is int and 0<frames<=500000,'bounded native output extent')
    text=original();start=text.index('static constexpr std::array<s16, 0x200> gauss = {{')
    tabletext=text[start:].split('{{',1)[1].split('}};',1)[0];tabletext=re.sub(r'//[^\n]*','',tabletext)
    table=[int(v.strip(),0) for v in tabletext.split(',') if v.strip()];require(len(table)==512,'Gaussian table shape')
    samples=np.asarray(decoded,dtype=np.int64);out=np.zeros(frames,dtype=np.int64)
    # Pinned KeyOn counter3<<12, four silent key-on frames; no envelope/gain.
    for at in range(4,frames):
        phase=(at-4)*pitch;index=3+(phase>>12);fraction=(phase>>4)&255
        require(index<len(samples),'Gaussian decode span exceeds terminal coverage')
        weights=(table[255-fraction],table[511-fraction],table[256+fraction],table[fraction])
        out[at]=sum((int(v)*w)>>14 for v,w in zip(samples[index-3:index+1],weights))>>1
    return out,dict(pinned_source_sha256=SOURCE_SHA,pitch=pitch,initial_counter=3<<12,
        key_on_silent_frames=4,formula='sum((signed16_sample_i*signed16_weight_i)>>14)>>1',
        fractional_phase_period_frames=4096//__import__('math').gcd(pitch,4096),
        limit='Scalar pinned-table waveform only; no ADSR/gain/native block fetch clock, IRQ, allocation or audio capture')
