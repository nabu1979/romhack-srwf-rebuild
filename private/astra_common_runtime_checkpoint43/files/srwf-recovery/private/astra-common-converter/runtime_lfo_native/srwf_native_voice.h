#ifndef SRWF_NATIVE_VOICE_H
#define SRWF_NATIVE_VOICE_H
#include "srwf_owned_voice.h"
/* No installed hook. Binding lifecycle assumes previously owned audio retired.
 * l/s must already be initialized once and advanced to the SAME session.
 * Caller has validated each requested tone selects exactly one normal sample.
 * All original allocation paths must execute the observer exit hook.
 */
struct snv_api {
 void *opaque;
 int (*enter)(void *); /* original BIOS EnterCriticalSection return */
 void (*exit)(void *);
 int32_t (*keyon)(void *,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t,uint16_t);
};
struct snv_binding {
 struct svl_context *epochs;struct svs_adapter *shadow;struct sov_masks masks;
 struct snv_api api;uint8_t *seq_context;uint16_t owner,vab;
 uint32_t session,last_note;uint8_t fault;
 struct svl_token notes[24];uint8_t valid[24];
};
/* +1 allocator exhaustion (on) or stale stolen/retired lease (apply/off).
 * -1 rejected/configuration error; -2 native allocation side effects remain unverified.
 * -2 is never blindly rolled back. Binding refuses further new notes.
 */
int snv_init(struct snv_binding *,struct svl_context *,struct svs_adapter *,
             struct sov_masks,struct snv_api,uint8_t *,uint32_t,uint16_t,uint16_t);
int snv_note_on(struct snv_binding *,uint16_t,uint16_t,uint16_t,uint16_t,
                struct svs_values,uint32_t);
/* Explicit v2 boundary; neither callback may call native/MMIO/allocator APIs,
 * reenter snv_*, change binding/lease memory, or leave the critical section.
 * preflight runs before native KeyOn and MUST validate immutable source tables,
 * event/keyfit/sample mapping and final pitch/gain range for all possible slot
 * phases. It must not guess or reserve a physical slot and must have no effects.
 * calculate runs only after observed native allocation and exact-token claim.
 * It may update caller-owned pure oscillator state and must fill every value.
 * Its token carries the allocated physical voice, session, note and commit epoch.
 * Any nonzero calculate result or invalid value is post-native uncertainty:
 * fault/-2, no shadow apply, no implicit rollback of native or oscillator state.
 * Both return0 on success. No asynchronous calls/threads are supported. */
struct snv_calculation {
 void *opaque;
 int (*preflight)(void *,uint16_t program,uint16_t key,uint16_t velocity,uint16_t pan,uint32_t note);
 int (*calculate)(void *,struct svl_token,struct svs_values *);
};
int snv_note_on_calculated(struct snv_binding *,uint16_t,uint16_t,uint16_t,uint16_t,
                          const struct snv_calculation *,uint32_t);
int snv_note_off(struct snv_binding *,uint32_t);
int snv_apply(struct snv_binding *,uint32_t,struct svs_values);
/* Bind once before native allocator hook activation. No epoch resets. */
void snv_observer_bind(struct svl_context *);
void srwf_native_alloc_observe(unsigned voice);
#endif
