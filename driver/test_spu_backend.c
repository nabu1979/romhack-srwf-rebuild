#include "srwf_spu_backend.h"
#include <assert.h>
#include <stdio.h>
struct log {uint32_t address[256];uint16_t value[256];unsigned count;uint32_t owned;};
static void write16(void *context,uint32_t address,uint16_t value) {
    struct log *l=context;unsigned v;
    assert(l->count<256);
    if(address>=0x1f801c00 && address<0x1f801d80) {
        v=(address-0x1f801c00)/16;assert(l->owned&(1u<<v));
        assert((address&15)!=12 && !(address&1)); /* no ENVX write */
    } else {
        uint32_t mask;
        assert(address==0x1f801d88 || address==0x1f801d8a || address==0x1f801d8c || address==0x1f801d8e);
        mask=(uint32_t)value<<((address&2)?16:0);assert(mask && !(mask&~l->owned));
    }
    l->address[l->count]=address;l->value[l->count]=value;l->count++;
}
int main(void) {
    struct spu_note notes[]={{{0x1230,32},0x1240,0x1800,0x1000,0x1000,0x00ff,0x001f}};
    struct spu_backend b;struct log l={{0},{0},0,(1u<<2)|(1u<<20)};
    struct bgm_core c;uint32_t generation;
    struct bgm_event seq[]={{0,0,0,BGM_ON,0},{480,0,0,BGM_OFF,0},{960,0,0,BGM_END,0}};
    assert(spu_backend_init(&b,l.owned,0x1000,0x2000,notes,1,&l,write16)==BGM_OK && !l.count);
    assert(spu_backend_on(&b,20,0,&notes[0].sample)==BGM_OK && l.count==8);
    assert(l.address[3]==0x1f801d46 && l.value[3]==0x246); /* address/8, NOT /16 */
    assert(l.address[6]==0x1f801d4e && l.value[6]==0x248);
    assert(l.address[7]==0x1f801d8a && l.value[7]==0x10);
    spu_backend_off(&b,20);assert(l.address[8]==0x1f801d8e && l.value[8]==0x10);
    spu_backend_off(&b,20);assert(l.count==9);spu_backend_off(&b,1);assert(l.count==9);
    assert(spu_backend_on(&b,1,0,&notes[0].sample)==BGM_INVALID && l.count==9);
    assert(spu_backend_on(&b,2,1,&notes[0].sample)==BGM_INVALID && l.count==9);
    {struct bgm_sample bad={0x1240,32};assert(spu_backend_on(&b,2,0,&bad)==BGM_INVALID && l.count==9);}
    notes[0].pitch=0x4000;assert(spu_backend_on(&b,2,0,&notes[0].sample)==BGM_INVALID && l.count==9);notes[0].pitch=0x1000;
    bgm_init(&c);
    assert(bgm_start(&c,seq,3,&notes[0].sample,1,0x1000,0x2000,l.owned,480,500000,spu_backend_callbacks(&b),&generation)==BGM_OK);
    assert(bgm_advance(&c,generation,0,10)==BGM_OK && c.active==(1u<<2));
    assert(l.address[16]==0x1f801d88 && l.value[16]==4);
    assert(bgm_stop(&c,generation)==BGM_OK && !b.active);
    assert(l.address[17]==0x1f801d8c && l.value[17]==4);
    /* Adapter rejects mismatched note table instead of silent core success. */
    seq[0].note=1;
    assert(bgm_start(&c,seq,3,&notes[0].sample,1,0x1000,0x2000,l.owned,480,500000,spu_backend_callbacks(&b),&generation)==BGM_OK);
    assert(bgm_advance(&c,generation,0,10)==BGM_INVALID && !c.active && l.count==18);
    assert(bgm_stop(&c,generation)==BGM_OK);
    puts("SPU backend fake-MMIO ownership/register/address tests passed");return 0;
}
