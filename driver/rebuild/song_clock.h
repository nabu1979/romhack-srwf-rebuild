#ifndef SRWF_SONG_CLOCK_H
#define SRWF_SONG_CLOCK_H
#include "main_ticks.h"
struct srsc_start { uint32_t pending; };
/* Arm only after a successful new Play, including a restart of the same song.
 * First service begins at score time zero; subsequent service retains all
 * elapsed tickets, including gaps larger than the four-callback work budget. */
void srsc_bound(struct srsc_start *,int bound,int result);
int srsc_take(struct srmt_queue *,struct srsc_start *,uint32_t *skipped);
#endif
