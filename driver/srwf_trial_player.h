#ifndef SRWF_TRIAL_PLAYER_H
#define SRWF_TRIAL_PLAYER_H
#include "srwf_stream_player.h"
#include "srwf_native_voice.h"
#include "srwf_trial_tables.h"
struct stp_channel {uint8_t volume,expression,combined,pan,bend;};
struct stp_note {uint32_t id;uint16_t pitch;uint8_t live,channel,key,sample,velocity,mod;};
struct stp_player {struct sfp_player clock;struct snv_binding *native;struct stp_channel channels[16];struct stp_note notes[24];uint32_t generation,phase,dropped,stolen,magic;uint16_t master_left,master_right;uint8_t paused;int fault;};
/* Once only on a fresh, unbound object; never erase live ownership. */
void stp_init(struct stp_player *);
int stp_start(struct stp_player *,struct snv_binding *,const uint8_t *,uint32_t);
int stp_advance_us(struct stp_player *,uint32_t,unsigned);
int stp_pause(struct stp_player *,int);
int stp_master(struct stp_player *,unsigned,unsigned);
void stp_stop(struct stp_player *);
/* Prototype tick binding. Caller establishes lifetime and native hooks first.
 * Nominal60Hz is a diagnostic assumption, NOT measured game clock fidelity. */
int stp_tick_bind(struct stp_player *);
void srwf_native_tick_dispatch(void);
#endif
