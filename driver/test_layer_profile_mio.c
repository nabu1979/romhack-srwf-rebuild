/* Optional private-table regression; includes legacy implementation read-only
 * to compare its exact accepted value calculation, not a copied formula. */
#include "srwf_layer_profile.h"
#include "srwf_trial_player.c"
#include <assert.h>
#include <stdio.h>
#include <string.h>
extern const struct slp_profile mio_profile;
int main(void){
 struct slp_state state;struct stp_player old;unsigned k,vel,bi,ph,mod;unsigned long checked=0;
 static const unsigned bends[5]={0,32,64,96,127};
 assert(!slp_init(&state,&mio_profile));stp_init(&old);old.master_left=old.master_right=127;
 old.channels[0].volume=old.channels[0].expression=old.channels[0].combined=127;old.channels[0].pan=255;
 for(k=0;k<SRWF_TRIAL_KEYFIT_COUNT;k++){
  const struct srwf_trial_keyfit *fit=&srwf_trial_keyfits[k];unsigned sample=fit->sample;
  struct sfl_event e={0},ctl={0};struct stp_note n={0};
  e.kind=SFL_NOTE;e.key=fit->key;e.sample=(uint8_t)sample;e.region=(uint16_t)sample;e.program=srwf_trial_regions[sample].source_program;e.pitch=4096;
  n.key=e.key;n.sample=e.sample;n.pitch=e.pitch;
  ctl.kind=SFL_PROGRAM;ctl.program=e.program;assert(!slp_control(&state,&ctl));
  for(vel=1;vel<128;vel++)for(bi=0;bi<5;bi++)for(ph=0;ph<4;ph++)for(mod=0;mod<2;mod++){
   struct svs_values a={0},b={0};int ra,rb;
   e.velocity=(uint8_t)vel;n.velocity=e.velocity;n.mod=(uint8_t)mod;old.phase=ph<<30;
   old.channels[0].bend=(uint8_t)bends[bi];ctl.kind=SFL_BEND;ctl.value=(uint8_t)bends[bi];assert(!slp_control(&state,&ctl));
   ra=values(&old,&n,&a);rb=slp_values(&state,&e,mod,old.phase,&b);
   assert((ra==0)==(rb==0));if(!ra)assert(!memcmp(&a,&b,sizeof a));checked++;
  }
 }
 { /* Current program conversion occurs at bend receive, not program change. */
  struct sfl_event c={0};c.kind=SFL_PROGRAM;c.program=1;assert(!slp_control(&state,&c));
  c.kind=SFL_BEND;c.value=96;assert(!slp_control(&state,&c));assert(state.channels[0].bend_word==256);
  c.kind=SFL_PROGRAM;c.program=0;assert(!slp_control(&state,&c));assert(state.channels[0].bend_word==256);
  c.kind=SFL_BEND;assert(!slp_control(&state,&c));assert(state.channels[0].bend_word==1536);
 }
 printf("accepted Mio profile: %lu legacy/dynamic value combinations match (including refusals)\n",checked);return 0;
}
