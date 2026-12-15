#ifndef ROUTE_A_CD_HW_H
#define ROUTE_A_CD_HW_H
#include "route_a_cd.h"

/* Native CD queue binding (PoC-B, docs section 16).
 *
 * The native loader is an 8-slot request queue (header
 * 0x8014fec8, slots 0x80154618) driven by a frame callback;
 * data and XA voice requests share it and run one at a time.
 * Resident chunks ride the same queue through the raw-read
 * entry 0x8005a828(file_id, offset, dst, size), so they
 * serialize with native loads and battle voices by
 * construction.  Files are addressed by ID: unused IDs
 * (11, 12, 23-28) get their name-table entries pointed at the
 * stream files before the driver's initial CdSearchFile pass,
 * which caches location/size like any native file.
 *
 * Arbitration policy: a chunk is issued only when the queue is
 * idle (driver state 2, no pending), so native work always
 * goes first and a resident chunk delays later native work by
 * at most one chunk (8 sectors).  The header running index is
 * NOT part of the idle test: the driver (0x8005c444) returns
 * to state 2 when pending reaches 0 without clearing running,
 * and only the promotion pass (0x8005a938, run when pending
 * is nonzero) resets it to -1.  After the first native load
 * completes, running therefore keeps pointing at the finished
 * slot while the queue is idle; requiring running == -1 made
 * the loader yield forever and no chunk was ever issued
 * (PoC-B TRIAL01, both tracks silent).  The
 * synchronous-read entry 0x8005a6ac returns -1 unless the
 * driver is in state 2, then queues through 0x80059de8; a
 * resident chunk in flight (state 3) could therefore drop a
 * native load whose caller ignores the result, so a veneer
 * there waits (bounded) for our own chunk only.  Movie
 * streaming also bypasses the queue; the resident
 * stops issuing while movie/card IO is active.
 *
 * In this binding the loader's "lba" is the sector offset
 * within the stream file (track base 0). */
/* Queue idle test, split out for host tests: driver state 2
 * (queue processing) and no pending requests.  The running
 * index is deliberately not consulted (see above). */
static inline int ra_cd_hw_queue_idle(unsigned state, unsigned pending)
{
    return state == 2u && pending == 0u;
}
const struct ra_cd_io *ra_cd_hw_io(void);
void ra_cd_hw_set_file(unsigned file_id);
/* Queue-behind issue (section 46): while set, a chunk may be
 * appended behind native requests already in the queue
 * instead of waiting for a fully idle queue.  The resident
 * sets it only until the head is resident and the frontier
 * is comfortably ahead; the sync-read veneer waits for a
 * fully idle queue, so a queued chunk delays a native
 * synchronous read rather than dropping it. */
void ra_cd_hw_set_queue_behind(int on);
/* 1 while the native queue is fully idle right now. */
int ra_cd_hw_queue_idle_now(void);
/* 1 while a resident chunk is queued or running. */
int ra_cd_hw_our_slot_active(void);
/* Resident chunk slot index while queued/running, else -1. */
int ra_cd_hw_our_slot_index(void);
/* 1 if this native queue slot is a resident chunk (up to four
 * may be queued while pipelining). */
int ra_cd_hw_is_our_slot(int slot);
/* Packed queue observation: state | pending<<8 | (running+1)<<16. */
unsigned ra_cd_hw_queue_state(void);
/* Diagnostics: 0 issued, 1 queue-full rejects, 2 slot id. */
extern volatile unsigned ra_cd_hw_diag[8];
#endif
