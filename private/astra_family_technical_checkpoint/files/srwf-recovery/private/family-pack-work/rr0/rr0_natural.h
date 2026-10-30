#ifndef SRWF_UNCONNECTED_RR0_NATURAL_H
#define SRWF_UNCONNECTED_RR0_NATURAL_H
#include <stdint.h>
/* UNCONNECTED, no MMIO, timer writes, native calls or authority creation.
 * The runtime adapter must hold the native ownership/Flush exclusion throughout
 * validation -> decision -> native action -> acknowledge. Never use this model
 * as proof that a supplied ownership or post-Flush statement is true.
 */
struct rrn_identity { uint64_t epoch,note; uint32_t session,bank_generation,sample_certificate; uint8_t voice; };
/* qualified means an externally authenticated pinned core at CPU100%, timer1
 * MODE0x100 and zero-only COUNT resets. domain is nonzero and must change on
 * EVERY timing-affecting GPU/timer/config write, not just when sampled GPUSTAT
 * differs. Sampling equal endpoints cannot rule out ABA writes. Lack of such
 * an observer means qualified MUST be zero. No read of timer MODE is needed.
 */
enum rrn_clock_source { RRN_HBLANK=1, RRN_OWNED_TIMER2_DIV8=2 };
/* For OWNED_TIMER2_DIV8, domain is the exclusive lease epoch and qualification
 * requires no sync/target reset and only zero COUNT resets. GPU timing is not
 * relevant. Reads are synchronized; wraps/decreases earn zero, never modulo
 * unwrap. Thus this lower bound does not assume a maximum observation gap.
 * Caller must not qualify an unowned timer or continue after lease invalidation.
 */
struct rrn_stamp { uint32_t domain; uint16_t count; uint8_t qualified,source; };
struct rrn_clock { uint32_t domain,elapsed_lower; uint16_t previous; uint8_t valid,source; };
/* Mathematical elapsed lower bound under the documented interval preconditions. */
uint32_t rrn_interval_lower(uint16_t previous,uint16_t current);
uint32_t rrn_timer2_lower(uint16_t previous,uint16_t current);
void rrn_clock_begin(struct rrn_clock *,struct rrn_stamp);
/* A domain change/unqualified interval discards credit and rebaselines. */
uint32_t rrn_clock_observe(struct rrn_clock *,struct rrn_stamp);

enum rrn_phase { RRN_IDLE,RRN_QUEUED,RRN_POST_FLUSH,RRN_ISSUED,RRN_DONE,RRN_STALE,RRN_FAILED };
enum rrn_action { RRN_ERROR=-1,RRN_WAIT=0,RRN_NATURAL_RELEASE=1,RRN_NO_AUTHORITY=2,RRN_FORCE_RELEASE=3 };
/* Sample certificate must be separately validated against loaded immutable
 * ADPCM: no repeat/noise/pitch modulation, known terminating block, correct
 * start/loop addresses and constant supported pitch. RR0 source identity and
 * original gate are retained by the caller; the generic model embeds no song.
 */
struct rrn_gate {
 struct rrn_identity identity; struct rrn_clock clock;
 uint32_t serial,flush_witness; uint8_t phase,gate_requested,poisoned;
};
void rrn_init(struct rrn_gate *); /* once per lifetime, never while callbacks exist */
int rrn_begin(struct rrn_gate *,struct rrn_identity,uint32_t *serial);
/* Caller-proven exact normal Flush consumed this onset's KON. Nonzero witness
 * must identify that actual call and strictly increase across this gate lifetime;
 * passing zero pending bits alone is not proof.
 * identity/current_owned reflect BOTH native lease and shadow ownership.
 */
int rrn_post_flush(struct rrn_gate *,uint32_t,struct rrn_identity,int current_owned,
                  uint32_t witness,uint32_t pending_kon,uint32_t pending_kof,struct rrn_stamp);
int rrn_request_gate(struct rrn_gate *,uint32_t,struct rrn_identity,int current_owned);
/* ENDX is a synchronized read-only SPU snapshot, never a host prediction. After
 * >=8 conservative elapsed samples from post-Flush, same-epoch ENDX proves the
 * certified one-shot completed. Until then retain native lease AND sample bank.
 */
int rrn_observe(struct rrn_gate *,uint32_t,struct rrn_identity,int current_owned,
                struct rrn_stamp,uint32_t endx,uint32_t pending_kon,uint32_t pending_kof);
/* Stop/pause/cancel explicitly bypass natural completion, never ownership. */
int rrn_force(struct rrn_gate *,uint32_t,struct rrn_identity,int current_owned);
/* Call after exactly the returned native release action. Native failure retains
 * FAILED state; no successful retirement/bank release may be fabricated.
 */
int rrn_ack(struct rrn_gate *,uint32_t,int native_result);
#endif
