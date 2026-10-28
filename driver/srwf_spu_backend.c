#include "srwf_spu_backend.h"

static int valid(const struct spu_note *n,uint32_t lo,uint32_t hi) {
    uint32_t a=n->sample.address,bytes=n->sample.bytes;
    /* Conservative positive fixed volume only; sweep/phase not implemented. */
    if (!bytes || (bytes&15) || (a&15) || a<lo || a>=hi || bytes>hi-a ||
        n->repeat_address<a || n->repeat_address>=a+bytes ||
        (n->repeat_address&15) || !n->pitch || n->pitch>0x3fff ||
        n->left>0x3fff || n->right>0x3fff) return 0;
    return 1;
}

int spu_backend_init(struct spu_backend *b,uint32_t owned,uint32_t lo,
                      uint32_t hi,const struct spu_note *notes,size_t count,
                      void *context,void (*write16)(void *,uint32_t,uint16_t)) {
    size_t i;
    if(!b || !owned || (owned&0xff000000u) || lo>=hi || hi>512u*1024u ||
       !notes || !count || count>65536u || !write16) return BGM_INVALID;
    for(i=0;i<count;i++) if(!valid(notes+i,lo,hi)) return BGM_INVALID;
    /* Only initialize a fresh/stopped adapter. No global hardware reset. */
    b->owned=owned;b->active=0;b->ram_start=lo;b->ram_end=hi;
    b->notes=notes;b->note_count=count;b->context=context;b->write16=write16;
    return BGM_OK;
}

int spu_backend_on(void *context,unsigned voice,uint16_t note,const struct bgm_sample *sample) {
    struct spu_backend *b=context;const struct spu_note *n;uint32_t base;
    if(!b || voice>=24 || !(b->owned&(1u<<voice)) || note>=b->note_count ||
       !sample) return BGM_INVALID;
    n=b->notes+note;
    if(!valid(n,b->ram_start,b->ram_end) || sample->address!=n->sample.address ||
       sample->bytes!=n->sample.bytes) return BGM_INVALID;
    base=0x1f801c00u+voice*16u;
    b->write16(b->context,base+0,n->left);
    b->write16(b->context,base+2,n->right);
    b->write16(b->context,base+4,n->pitch);
    b->write16(b->context,base+6,(uint16_t)(sample->address>>3));
    b->write16(b->context,base+8,n->adsr1);
    b->write16(b->context,base+10,n->adsr2);
    b->write16(b->context,base+14,(uint16_t)(n->repeat_address>>3));
    /* Write-only key flags: single bit, never read/modify/write others. */
    b->write16(b->context,0x1f801d88u+(voice>=16?2u:0u),(uint16_t)(1u<<(voice&15)));
    b->active|=1u<<voice;return BGM_OK;
}

void spu_backend_off(void *context,unsigned voice) {
    struct spu_backend *b=context;
    if(!b || voice>=24 || !(b->active&b->owned&(1u<<voice))) return;
    b->write16(b->context,0x1f801d8cu+(voice>=16?2u:0u),(uint16_t)(1u<<(voice&15)));
    b->active&=~(1u<<voice);
}

struct bgm_backend spu_backend_callbacks(struct spu_backend *b) {
    struct bgm_backend io={b,spu_backend_on,spu_backend_off};return io;
}
