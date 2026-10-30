#ifndef SRWF_RR0_MAIN_PROBE_H
#define SRWF_RR0_MAIN_PROBE_H
#include <stdint.h>
/* OWN scalar diagnostics, not copied RAM, MMIO or an authority certificate.
 * sequence odd means publication was interrupted; read only an even stable
 * sequence AND phase tag0x52010000/1 (allzero is not a capture). Native exclusion makes each captured source set internally coherent.
 * phase has format tag0x52010000, low bit0=pre MAIN /1=post MAIN service.
 * reasons: bit0 !pin, bit1 unknown, bit2 dirty, bit3 tracked, bit4 force_pending.
 * state: held/seq_closed/deferred/closed/stop_requested/RRDfault bits0..5.
 * rra_state: pin/failed/unknown/active/stopped bits0..4.
 * latest updates every service; last_blocked only when pre-MAIN actually blocks.
 * No diagnostic field affects native dispatch, free or replay decisions. Added
 * instructions are not a runtime timing/WCET noninterference claim.
 */
struct rmp_probe {
 uint32_t sequence,phase,frame,generation;
 uint32_t reasons,dirty,tracked,force;
 uint32_t state,bank_ready,generic_pending,native_busy;
 uint32_t errors,rra_state,consumed,releases;
};
extern volatile struct rmp_probe rmp_latest,rmp_last_blocked;
#endif
