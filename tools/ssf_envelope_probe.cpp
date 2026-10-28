// Isolated synthetic constant-sample EG probe for one trial program6 region.
// No original assets or driver; link approved fixed core objects only.
#include <ssfplay/ssfplay.h>
#include <cstdint>
#include <cstdio>
#include <string>
namespace MDFN_IEN_SSFPLAY {void SOUND_Write16(uint32_t,uint16_t);}
int main(int argc,char**argv){if(argc!=3)return 2;for(int i=1;i<3;i++)if(std::string(argv[i]).find("/private/")==std::string::npos)return 2;
 ssfplay_config c;ssfplay_config_init(&c);c.length_ms=1000;c.fade_ms=0;ssfplay_decoder*d=nullptr;if(ssfplay_open(argv[1],&c,&d)!=SSFPLAY_OK)return 1;
 using MDFN_IEN_SSFPLAY::SOUND_Write16;
 SOUND_Write16(0x100400,0x020f); // 4-Mbit RAM, unity master.
 SOUND_Write16(0x100002,0x2000);SOUND_Write16(0x100004,0);SOUND_Write16(0x100006,64);
 SOUND_Write16(0x100008,(6<<11)|16);SOUND_Write16(0x10000a,18); // Actual trial AR16,D2R6,RR18,KRS0.
 SOUND_Write16(0x10000c,0);SOUND_Write16(0x10000e,0);SOUND_Write16(0x100010,0x68c1); // Actual program6 first-note pitch.
 SOUND_Write16(0x100012,0);SOUND_Write16(0x100014,0);SOUND_Write16(0x100016,0xe000);
 SOUND_Write16(0x100000,0x1820); // KEYON execute, forward loop, 16-bit synthetic constant.
 FILE*f=fopen(argv[2],"wb");if(!f){ssfplay_close(d);return 1;}int16_t pcm[4410*2];size_t got=0;
 auto render=[&](){auto r=ssfplay_render(d,pcm,4410,&got);return r==SSFPLAY_OK&&got==4410&&fwrite(pcm,4,got,f)==got;};
 bool ok=render(); // 100 ms; hardware internally buffered, release boundary documented.
 SOUND_Write16(0x100000,0x1020);for(int i=0;i<4&&ok;i++)ok=render();fclose(f);ssfplay_close(d);return ok?0:1;}
