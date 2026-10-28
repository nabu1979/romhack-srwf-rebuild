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
int snv_note_off(struct snv_binding *,uint32_t);
int snv_apply(struct snv_binding *,uint32_t,struct svs_values);
/* Bind once before native allocator hook activation. No epoch resets. */
void snv_observer_bind(struct svl_context *);
void srwf_native_alloc_observe(unsigned voice);
#endif
