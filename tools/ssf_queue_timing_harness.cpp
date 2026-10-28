// Authored bounded SSF reference host; no original game bytes or emulator changes.
// Plan: "SRHP", LE32 version=1,count; records LE32 kind,address,length + payload.
// kind1 RAM patch; kind2 16-byte queue command; kind3 read16 snapshot address
// (length=0); kind4 wait16-zero; kind5 wait high byte zero (length=0).
// kind6 effect-return mute only: addr=0x100016+slot*32 (slot<16), len=0.
// Preserves all word bits except EFSDL[7:5]; diagnostic only.
// kind7 bounded read16-equals barrier; two-byte BE expected payload. All plans prevalidated before opening.
#include <ssfplay/ssfplay.h>
#include "ssfplay_capture.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <stdexcept>
#include <vector>
#include <string>
#include <algorithm>
namespace MDFN_IEN_SSFPLAY {
uint16_t SOUND_Read16(uint32_t); void SOUND_Write8(uint32_t,uint8_t);
void SOUND_Write16(uint32_t,uint16_t);
}
using namespace MDFN_IEN_SSFPLAY;
struct Rec {uint32_t kind,addr,len;std::vector<uint8_t> data;};
static uint32_t u32(std::istream& f){unsigned char b[4];if(!f.read((char*)b,4))throw std::runtime_error("truncated plan");return uint32_t(b[0])|(uint32_t(b[1])<<8)|(uint32_t(b[2])<<16)|(uint32_t(b[3])<<24);}
static void put16(FILE*f,uint32_t x){fputc(x&255,f);fputc((x>>8)&255,f);}static void put32(FILE*f,uint32_t x){put16(f,x);put16(f,x>>16);}
static bool queues_empty(){for(unsigned i=0;i<8;i++)if(SOUND_Read16(0x700+16*i))return false;return true;}
static void render(ssfplay_decoder*d,int16_t*p,size_t n){size_t got=0;if(ssfplay_render(d,p,n,&got)!=SSFPLAY_OK||got!=n)throw std::runtime_error("render failed/short");}
int main(int argc,char**argv){ssfplay_decoder*d=nullptr;FILE*w=nullptr;try{
 if(argc!=6&&argc!=7)throw std::runtime_error("usage: harness input.ssf plan.bin output.wav metadata.json seconds(1..120) [registers.csv]");
 if(argc==7&&std::string(argv[6]).find("/private/")==std::string::npos)throw std::runtime_error("capture path must be private");
 unsigned seconds=unsigned(std::stoul(argv[5]));if(!seconds||seconds>120)throw std::runtime_error("duration bound");
 for(int i=1;i<5;i++)if(std::string(argv[i]).find("/private/")==std::string::npos)throw std::runtime_error("all data paths must be private");
 std::ifstream pf(argv[2],std::ios::binary);char magic[4];pf.read(magic,4);if(std::string(magic,4)!="SRHP"||u32(pf)!=1)throw std::runtime_error("plan format");uint32_t count=u32(pf);if(count>2048)throw std::runtime_error("record count");std::vector<Rec> recs;std::vector<uint32_t> muted;
 for(uint32_t i=0;i<count;i++){Rec r;r.kind=u32(pf);r.addr=u32(pf);r.len=u32(pf);if(r.len>524288)throw std::runtime_error("length bound");
 if(r.kind==1){if(r.addr>=0x80000||r.len>0x80000-r.addr)throw std::runtime_error("RAM bound");}
 else if(r.kind==2){if(r.len!=16||r.addr<0x700||r.addr>0x770||(r.addr&15))throw std::runtime_error("command bound");}
 else if(r.kind==7){if(r.len!=2||(r.addr&1)||!(r.addr<0x80000||(r.addr>=0x100000&&r.addr<0x101000)))throw std::runtime_error("expect bound");}
 else if(r.kind==6){if(r.len||r.addr<0x100016||r.addr>0x1001f6||(r.addr-0x100016)%32)throw std::runtime_error("effect mute bound");}
 else if(r.kind==3||r.kind==4||r.kind==5){if(r.len||(r.addr&1)||!(r.addr<0x80000||(r.addr>=0x100000&&r.addr<0x101000)))throw std::runtime_error("read bound");}
 else {throw std::runtime_error("unknown kind");}
 r.data.resize(r.len);if(r.len&&!pf.read((char*)r.data.data(),r.len))throw std::runtime_error("truncated payload");recs.push_back(r);}
 if(pf.peek()!=EOF)throw std::runtime_error("trailing plan");
 ssfplay_config c;ssfplay_config_init(&c);c.sample_rate=44100;c.length_ms=(seconds+30)*1000;c.fade_ms=0;
 if(ssfplay_open(argv[1],&c,&d)!=SSFPLAY_OK)throw std::runtime_error(ssfplay_last_error());
 if(argc==7&&ssfplay_capture_begin(d)!=SSFPLAY_OK)throw std::runtime_error("capture begin");
 int16_t pcm[882];uint64_t preroll=0;auto quantum=[&](){render(d,pcm,441);preroll+=441;};quantum();
 auto wait=[&](uint32_t addr,bool queue){unsigned tries=0;while(queue?!queues_empty():SOUND_Read16(addr)!=0){if(tries++>=500)throw std::runtime_error("5-second wait timeout");quantum();}};
 wait(0,true); for(unsigned i=0;i<100;i++)quantum(); // Explicit 1 s pre-roll; initial host command batch consumed; not proof of DSP completion.
 std::vector<uint32_t> reads={0x504,0x524,0x534,0x53c};std::vector<uint16_t> before;
 for(const Rec&r:recs){if(r.kind==7){unsigned tries=0;uint16_t expected=uint16_t((r.data[0]<<8)|r.data[1]);while(SOUND_Read16(r.addr)!=expected){if(tries++>=500)throw std::runtime_error("expected register timeout");quantum();}continue;}if(r.kind==6){muted.push_back(r.addr);SOUND_Write16(r.addr,SOUND_Read16(r.addr)&~uint16_t(0xe0));continue;}if(r.kind==3){reads.push_back(r.addr);continue;}if(r.kind==4){wait(r.addr,false);continue;}if(r.kind==5){unsigned tries=0;while(SOUND_Read16(r.addr)>>8){if(tries++>=500)throw std::runtime_error("busy-byte timeout");quantum();}continue;}if(r.kind==2){wait(0,true);before.clear();for(uint32_t a:reads)before.push_back(SOUND_Read16(a));}
 unsigned start=r.kind==2?2:0;for(unsigned j=start;j<r.len;j++)SOUND_Write8(r.addr+j,r.data[j]);if(r.kind==2)SOUND_Write16(r.addr,uint16_t((r.data[0]<<8)|r.data[1]));}
 w=fopen(argv[3],"wb");if(!w)throw std::runtime_error("output open");uint32_t bytes=seconds*44100*4;fwrite("RIFF",1,4,w);put32(w,bytes+36);fwrite("WAVEfmt ",1,8,w);put32(w,16);put16(w,1);put16(w,2);put32(w,44100);put32(w,176400);put16(w,4);put16(w,16);fwrite("data",1,4,w);put32(w,bytes);
 std::ofstream m(argv[4]);m<<"{\"kind\":\"isolated_source_driver_reference_not_full_game\",\"sample_rate\":44100,\"preroll_frames\":"<<preroll<<",\"before_start_reads16\":[";for(size_t i=0;i<before.size();i++){if(i)m<<',';m<<'['<<reads[i]<<','<<before[i]<<']';}m<<"],\"snapshots\":[";
 uint64_t nonzero=0,mute_violations=0;unsigned peak=0;for(unsigned q=0;q<seconds*100;q++){render(d,pcm,441);for(uint32_t a:muted)mute_violations+=(SOUND_Read16(a)&0xe0)!=0;for(int16_t v:pcm){unsigned a=v<0?unsigned(-int(v)):unsigned(v);peak=std::max(peak,a);nonzero+=v!=0;put16(w,uint16_t(v));}if(q<20||q%100==0){if(q)m<<',';m<<"{\"frame\":"<<(q+1)*441<<",\"reads16\":[";for(size_t i=0;i<reads.size();i++){if(i)m<<',';m<<'['<<reads[i]<<','<<SOUND_Read16(reads[i])<<']';}m<<"],\"efreg\":[";for(unsigned i=0;i<16;i++){if(i)m<<',';m<<SOUND_Read16(0x100ec0+2*i);}m<<"],\"slot_word0\":[";for(unsigned i=0;i<32;i++){if(i)m<<',';m<<SOUND_Read16(0x100000+32*i);}m<<"]}";}}
 m<<"],\"nonzero_samples\":"<<nonzero<<",\"mute_violation_observations\":"<<mute_violations<<",\"peak\":"<<peak<<",\"frames\":"<<seconds*44100<<"}\n";if(ferror(w)||!m)throw std::runtime_error("write failed");fclose(w);w=nullptr;if(argc==7){ssfplay_capture_end(d);size_t n=0;const ssfplay_capture_event* events=ssfplay_capture_events(d,&n);std::ofstream csv(argv[6]);csv<<"sample,address,value,from_word_write\n";for(size_t i=0;i<n;i++){const auto&e=events[i];if(e.type==SSFPLAY_CAPTURE_REGISTER_WRITE || (e.type==SSFPLAY_CAPTURE_RAM_WRITE && (e.address==0x8840 || e.address==0x8842 || (e.address>=0x8a00 && e.address<0x8e00))))csv<<e.sample<<','<<e.address<<','<<unsigned(e.value)<<','<<unsigned(e.from_word_write)<<'\n';}if(!csv)throw std::runtime_error("capture write");}ssfplay_close(d);d=nullptr;return 0;
 }catch(const std::exception&e){fprintf(stderr,"reference harness: %s\n",e.what());if(w)fclose(w);if(d)ssfplay_close(d);return 1;}}
