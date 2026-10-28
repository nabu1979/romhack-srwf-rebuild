#include "srwf_release_tail.h"
struct svl_context probe_epochs;struct svs_adapter probe_shadow;struct sov_masks probe_masks;
struct svl_batch probe_batch;struct srt_token probe_tail;
int probe_init(void){svl_init(&probe_epochs);if(svl_session(&probe_epochs,1))return -1;
 if(svs_init(&probe_shadow,(uint8_t*)0x80150a90,54*24,(uint8_t*)0x80150fc0,16*24,(uint8_t*)0x80150fa0,24))return -1;
 if(svs_generation(&probe_shadow,1))return -1;return sov_masks_init(&probe_masks,(uint8_t*)0x80150a80,4,(uint8_t*)0x80151188,4);}
int probe_claim(void){uint8_t voice=0;if(svl_prepare(&probe_epochs,&probe_batch,1,&voice,1))return -1;
 if(svl_commit(&probe_epochs,&probe_batch))return -1;return svs_claim(&probe_shadow,1,0,1,0,1,23,34);}
int probe_stop(void){return srt_stop_capture_locked(&probe_epochs,&probe_shadow,probe_masks,probe_batch.tokens[0],&probe_tail);}
int probe_apply(void){return srt_apply_locked(&probe_epochs,&probe_shadow,probe_masks,&probe_tail,100,200,610);}
