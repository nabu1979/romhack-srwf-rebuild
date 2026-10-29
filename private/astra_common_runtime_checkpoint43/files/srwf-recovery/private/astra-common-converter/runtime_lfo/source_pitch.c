#include "source_pitch.h"
int srp_word(unsigned value,unsigned range,int16_t*out){
 if(!out||value>127||range>13)return -1;
 *out=(int16_t)(((int)value-64)*4*(int)(range==13?24:range));return 0;
}
int srp_register(const struct srp_tables*t,unsigned key,unsigned unity,int fine,int bend,uint16_t*out){
 int value,whole;unsigned index,packed,idx,fns;
 if(!t||!out||!t->packed_octave||!t->fns||t->packed_count!=192||t->fns_count!=1536||key>127||unity>127||fine<-128||fine>127||bend<-6144||bend>6048)return -1;
 value=fine+bend;whole=value>=0?value/256:-((255-value)/256);
 index=(unsigned)((int)key+96-(int)unity+whole)&255;
 if(index>=192)return -1;
 packed=t->packed_octave[index];idx=(((packed<<8)|((unsigned)value&255))&0xffe)>>1;
 if(idx>=1536)return -1;
 fns=t->fns[idx]+256*(unsigned)(idx>=0x1ef)+256*(unsigned)(idx>=0x383)+256*(unsigned)(idx>=0x4d9);
 *out=(uint16_t)(((packed<<7)&0x7800)|fns);return 0;
}
