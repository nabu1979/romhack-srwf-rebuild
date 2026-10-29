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
struct sln_note {uint32_t id;struct sfl_event event;uint8_t live,wheel_gate;};
struct sln_tail {struct srt_token token;struct sfl_event event;uint8_t wheel_gate;};
/* Optional state-aware calculation, preserving per-voice CC1 reception. */
typedef int (*sln_state_fn)(void *,const struct sfl_event *,uint32_t id,unsigned wheel_gate,uint32_t phase,struct svs_values *);
/* Opt-in post-allocation calculators. Caller owns immutable hook/context memory.
 * preflight is side-effect-free; allocated receives the committed native token.
 * current/retire operate on retained pure state, never native/MMIO. */
struct sln_calculated_values {
 int (*preflight)(void *,const struct sfl_event *,uint32_t);
 int (*allocated)(void *,const struct sfl_event *,uint32_t,struct svl_token,struct svs_values *);
 int (*current)(void *,const struct sfl_event *,uint32_t,unsigned,struct svs_values *);
 int (*retire)(void *,uint32_t);
};
struct sln_adapter {
 struct snv_binding *native;const struct sln_region *regions;uint32_t region_count,generation,last_id;
 struct sln_values values;sln_state_fn state_values;uint32_t phase;struct sln_note notes[24];struct sln_tail tails[24];uint32_t dropped,stolen;uint8_t bound,fault,retain_tails,unresolved;
 const struct sln_calculated_values *calculated;
};
/* Fresh object only. Rebind requires all owned notes already canceled. */
void sln_init(struct sln_adapter *);
int sln_bind(struct sln_adapter *,struct snv_binding *,const struct sln_region *,uint32_t,
             struct sln_values,uint32_t generation);
/* Opt-in only after proving srt bounded allocator/KON assumptions. Fresh/idle. */
/* Set only while idle. wheel_gate starts at zero for each new voice; the
 * calculator decides whether its region is wheel-gated. phase is an explicit
 * Q0.32 cycle supplied by the verified timing owner, not wall-clock guessed here. */
int sln_state_values(struct sln_adapter *,sln_state_fn);
int sln_refresh(struct sln_adapter *,uint32_t generation,uint32_t phase);
/* Stage ABI appends one pointer. All consumers must rebuild with this header.
 * Calculated mode rejects Q0.32 refresh: the bridge must explicitly set its
 * absolute sample clock, then call the phase-free refresh below. */
int sln_calculated_values(struct sln_adapter *,const struct sln_calculated_values *);
int sln_refresh_calculated(struct sln_adapter *,uint32_t generation);
/* Ownership maintenance only: no value evaluation, score step or native Flush.
 * Use only inside one serialized native callback, with its bridge clock checked
 * first. Event-specific calculations and allocation-time reaps remain intact. */
int sln_reap_calculated(struct sln_adapter *,uint32_t generation);
int sln_tail_mode(struct sln_adapter *,int enabled);
int sln_on(void *,uint32_t,uint32_t,const struct sfl_event *);
void sln_off(void *,uint32_t,uint32_t);
int sln_control(void *,uint32_t,const struct sfl_event *);
void sln_cancel(void *,uint32_t);
/* Default gate-off is established retirement. Opt-in tails never write ADSR
 * and are discarded on any ownership uncertainty. Keep sample memory alive.
 * unresolved latches uncertain native side effects: even successful known-token
 * retirement does not permit unbinding/rebind/unload. External verified engine
 * reset/lifetime reconciliation is required; never clear it as a retry shortcut. */
#endif
