#ifndef SRWF_OPT_IN_RR0_NATIVE_ADAPTER_H
#define SRWF_OPT_IN_RR0_NATIVE_ADAPTER_H
#include "srwf_layer_native.h"
#include "rr0_natural.h"
/* Isolated pinned-DuckStation candidate; no production wiring. All callbacks
 * and immutable certificate/bank memory outlive this object. The caller owns
 * the single native exclusion, original allocator observer and run qualification.
 * No proof for PS hardware, cheats, savestates or unknown host/register writers.
 * Original VAB/sample backing is retained; bank release additionally requires
 * qualified IRQ9-disabled continuity. Untracked/stolen/uncertain lifetime is
 * latched held until authoritative external reconciliation (not implemented).
 */
#define RRA_POLL_LIMIT 4096u
#define RRA_FASTEST_LINEAR_SHIFT0 1u
struct rra_io {
 void *context;
 uint16_t (*read16)(void *,uint32_t); /* actual synchronized MMIO for ENDX */
 uint32_t (*read32)(void *,uint32_t); /* native mode/base, read-only */
 struct rrn_stamp (*stamp)(void *); /* qualified fresh CPU-max source3 only */
};
struct rra_slot {struct rrn_gate gate;struct srt_token released;struct rrn_clock release_clock;uint32_t serial;uint8_t tracked,force_pending,koff_consumed;};
struct rra_adapter {
 struct sln_adapter *layer;struct rra_io io;struct rra_slot slots[24];
 uint32_t depth,bank_generation,flush_serial,emitted,emitted_koff,polls,consumed,releases,forces,errors;
 uint8_t pinned,active,emit_seen,koff_seen,emit_bad,failed,stopped,unknown_force;int irq_cookie;
};
/* Initial idle opt-in. Selected bank must already be pinned; no authority made.
 * track is called immediately after successful sln_on commit, under exclusion.
 * force policy additionally checks exact certified shadow ADSR1=0x0CFF and
 * ADSR2=0x5FC0. All immutable nonrepeat/sample/pitch certificate guards remain
 * caller-authenticated; a nonzero certificate number is not self-authenticating.
 */
int rra_init(struct rra_adapter *,struct sln_adapter *,struct rra_io,uint32_t bank_generation);
int rra_track_locked(struct rra_adapter *,uint32_t note,uint32_t sample_certificate,unsigned force_policy);
/* Called from the TWO optional ABI wrappers; flush_enter obtains exclusion.
 * emit observes exact final a1 at native JAL0x800FE0A8, never a guessed pre-mask.
 * Original normal Flush and emit helper each still execute exactly once.
 */
void rra_flush_enter(struct rra_adapter *);
void rra_capture_emit(struct rra_adapter *,unsigned kind,uint32_t final_mask);
void rra_flush_leave(struct rra_adapter *);
/* Musical gate retains live native/calculated identity and selected bank. */
void rra_gate(void *,uint32_t generation,uint32_t note);
int rra_service(struct rra_adapter *);
/* Explicit paths bypass ENDX/warmup but never ownership. Pause retains binding;
 * cancel/Stop end the binding only after all actual owned releases succeed.
 */
int rra_force_off(struct rra_adapter *,uint32_t generation,uint32_t note);
int rra_pause(struct rra_adapter *,uint32_t generation);
int rra_cancel(struct rra_adapter *,uint32_t generation);
int rra_stop(struct rra_adapter *,uint32_t generation,int (*checked_stop)(void *),void *);
/* Native Close is void: callback must CHECK its postcondition and return0 only
 * after successful actual Close. Close is NOT called while force hazards remain.
 * Exact later KOFF consumption, >=8 CPU-max samples and synchronized ENVX0
 * under unchanged captured release token clear those hazards. Negative/unknown
 * or stationary clock retains bank pin and context; each call is bounded.
 * This does not infer audible silence or grant sample upload/free permission.
 */
int rra_close(struct rra_adapter *,uint32_t generation,int (*checked_stop)(void *),int (*checked_close)(void *),void *);
int rra_can_unpin(const struct rra_adapter *);
#endif
