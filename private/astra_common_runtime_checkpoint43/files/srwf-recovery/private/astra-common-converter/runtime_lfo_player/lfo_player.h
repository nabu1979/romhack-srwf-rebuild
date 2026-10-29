#ifndef SRWF_LFO_PLAYER_H
#define SRWF_LFO_PLAYER_H
#include "srwf_layer_native.h"
#include "layer_profile_v2.h"
#include "lfo_runtime.h"
#include "source_metadata.h"
#define SLP2_CADENCE_UNVERIFIED 1u
#define SLP2_SLOT_HISTORY_UNPROVEN 2u
#define SLP2_AUDIO_UNACCEPTED 4u
#define SLP2_LFO_ABOVE_60HZ_NYQUIST 8u
/* Per-song state. Pool/initial oscillator state/absolute clock belong to the
 * engine caller, not this object. No guessed 60Hz phase conversion or reset.
 * Fresh init only. All pointed-to tables, state, pool, native and sample memory
 * stay alive through cancellation, and longer if adapter.unresolved is set.
 * Successful cancel is NOT proof of physical SPU tail completion or safe sample
 * bank unload. Engine-global pool must outlive per-song control/profile state.
 * No concurrent/reentrant callers. Before adding IRQ refresh, serialize every
 * pool/control writer with event and native allocation callbacks; lease guards
 * alone do not protect an interrupted pure-state calculation. */
struct slp2_native {
 struct sln_adapter *adapter;struct slp_state *state;struct slr_pool *pool;
 const struct slm_region *metadata;const struct srp_tables *tables;
 uint32_t generation,at_sample,quality_flags,fastest_period_samples;
 struct slr_identity identities[24];uint8_t valid[24];
};
void slp2_native_init(struct slp2_native *);
int slp2_native_bind(struct slp2_native *,struct sln_adapter *,struct snv_binding *,
 const struct sln_region *,uint32_t,struct slp_state *,const struct slm_region *,
 const struct srp_tables *,struct slr_pool *,uint32_t generation,uint32_t at_sample);
/* Set before any stream callback at that absolute source sample. Equal time is
 * legal/idempotent; backwards or >=2^31 spans are rejected without mutation.
 * Clock does not imply a Flush or schedule an interrupt. Cancellation/recovery
 * may advance clock even while adapter fault is latched. */
int slp2_native_clock(struct slp2_native *,uint32_t generation,uint32_t at_sample);
int slp2_native_refresh(struct slp2_native *,uint32_t generation,uint32_t at_sample);
#endif
