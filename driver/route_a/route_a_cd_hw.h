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
 * fully idle (driver state 2, no pending, none running), so
 * native work always goes first and a resident chunk delays
 * later native work by at most one chunk (8 sectors).  The
 * synchronous-read entry 0x8005a6ac bypasses the queue and
 * fails (-1) while anything runs, with some callers ignoring
 * the result; a veneer there waits (bounded) for our own chunk
 * only.  Movie streaming also bypasses the queue; the resident
 * stops issuing while movie/card IO is active.
 *
 * In this binding the loader's "lba" is the sector offset
 * within the stream file (track base 0). */
const struct ra_cd_io *ra_cd_hw_io(void);
void ra_cd_hw_set_file(unsigned file_id);
/* 1 while a resident chunk is queued or running. */
int ra_cd_hw_our_slot_active(void);
/* Packed queue observation: state | pending<<8 | (running+1)<<16. */
unsigned ra_cd_hw_queue_state(void);
/* Diagnostics: 0 issued, 1 queue-full rejects, 2 slot id. */
extern volatile unsigned ra_cd_hw_diag[8];
#endif
