/* Bounded regression: losing a voice must not leave an old native token valid.
 * The fixture uses the restored calculated-adapter ABI, not PS game data. */
#include <srwf_layer_native.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int enter(void *p){(void)p;return 1;}
static void exit_(void *p){(void)p;}
static unsigned retires;
static int retire_(void *p,uint32_t id){(void)p;assert(id==528);retires++;return 0;}
static const struct sln_calculated_values callbacks={0,0,0,retire_};
static void wr16(uint8_t *p,unsigned x){p[0]=(uint8_t)x;p[1]=(uint8_t)(x>>8);}

static void run(int mode){
 struct svl_context epochs;struct svs_adapter shadow;struct snv_binding native;
 struct sln_adapter layer;uint8_t records[24*54],spu[24*16],dirty[24];
 uint8_t records_before[sizeof records],spu_before[sizeof spu],dirty_before[sizeof dirty];
 struct svl_context epochs_before;struct svs_adapter shadow_before;
 memset(&epochs,0,sizeof epochs);memset(&shadow,0,sizeof shadow);
 memset(&native,0,sizeof native);memset(&layer,0,sizeof layer);
 memset(records,0,sizeof records);memset(spu,0x35,sizeof spu);memset(dirty,0,sizeof dirty);
 epochs.session=2;epochs.slots[22].epoch=(mode==1||mode==3)?88:89;
 epochs.slots[22].active=1;epochs.slots[22].leased=(uint8_t)(mode!=0);
 epochs.slots[22].note=mode==2?529:(mode==1||mode==3?528:0);
 shadow.records=records;shadow.shadow=spu;shadow.dirty=dirty;shadow.generation=2;
 shadow.leases[22].note=mode==2?529:528;shadow.leases[22].owner=0;shadow.leases[22].vab=1;
 shadow.leases[22].program=4;shadow.leases[22].key=35;shadow.leases[22].valid=1;
 if(mode==1||mode==2){uint8_t *r=records+22*54;r[29]=1;wr16(r+16,0);wr16(r+24,1);wr16(r+20,4);wr16(r+14,35);}
 native.epochs=&epochs;native.shadow=&shadow;native.session=2;
 native.api.enter=enter;native.api.exit=exit_;native.valid[22]=1;
 native.notes[22].epoch=mode==2?89:88;native.notes[22].note=mode==2?529:528;
 native.notes[22].session=2;native.notes[22].voice=22;
 layer.native=&native;layer.generation=2;layer.bound=1;layer.calculated=&callbacks;
 layer.notes[0].id=528;layer.notes[0].live=1;retires=0;
 memcpy(records_before,records,sizeof records);memcpy(spu_before,spu,sizeof spu);
 memcpy(dirty_before,dirty,sizeof dirty);epochs_before=epochs;shadow_before=shadow;
 assert(sln_reap_calculated(&layer,2)==0);
 assert(!memcmp(records_before,records,sizeof records));assert(!memcmp(spu_before,spu,sizeof spu));
 assert(!memcmp(dirty_before,dirty,sizeof dirty));assert(!memcmp(&epochs_before,&epochs,sizeof epochs));
 assert(!memcmp(&shadow_before,&shadow,sizeof shadow));
 if(mode==0||mode==3){assert(!layer.notes[0].live);assert(!native.valid[22]);assert(retires==1);}
 if(mode==1){assert(layer.notes[0].live);assert(native.valid[22]);assert(retires==0);}
 if(mode==2){assert(!layer.notes[0].live);assert(native.valid[22]);assert(native.notes[22].note==529);assert(retires==1);}
}
int main(void){run(0);run(1);run(2);run(3);puts("stale token cleared; owned and newer voices preserved");return 0;}
