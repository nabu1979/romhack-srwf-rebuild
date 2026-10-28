#ifndef SRWF_LAYER_NATIVE_H
#define SRWF_LAYER_NATIVE_H
#include "srwf_layer_stream.h"
#include "srwf_native_voice.h"
#include "srwf_release_tail.h"
/* Experimental adapter; no hook or production player activation.
 * All tables/callback context must remain immutable/alive while bound. Mapping
 * must be validated against the staged VAB: exactly one normal tone per call. */
struct sln_region {uint8_t source_program,sample,key_low,key_high;int16_t native_program[16];};
struct sln_values {
 void *context;
 /* Calculate only: no MMIO/native calls. No fallback envelope or pitch. */
 int (*note)(void *,const struct sfl_event *,struct svs_values *);
 int (*control)(void *,const struct sfl_event *);
};
struct sln_note {uint32_t id;struct sfl_event event;uint8_t live;};
struct sln_tail {struct srt_token token;struct sfl_event event;};
struct sln_adapter {
 struct snv_binding *native;const struct sln_region *regions;uint32_t region_count,generation,last_id;
 struct sln_values values;struct sln_note notes[24];struct sln_tail tails[24];uint32_t dropped,stolen;uint8_t bound,fault,retain_tails;
};
/* Fresh object only. Rebind requires all owned notes already canceled. */
void sln_init(struct sln_adapter *);
int sln_bind(struct sln_adapter *,struct snv_binding *,const struct sln_region *,uint32_t,
             struct sln_values,uint32_t generation);
/* Opt-in only after proving srt bounded allocator/KON assumptions. Fresh/idle. */
int sln_tail_mode(struct sln_adapter *,int enabled);
int sln_on(void *,uint32_t,uint32_t,const struct sfl_event *);
void sln_off(void *,uint32_t,uint32_t);
int sln_control(void *,uint32_t,const struct sfl_event *);
void sln_cancel(void *,uint32_t);
/* Default gate-off is established retirement. Opt-in tails never write ADSR
 * and are discarded on any ownership uncertainty. Keep sample memory alive. */
#endif
