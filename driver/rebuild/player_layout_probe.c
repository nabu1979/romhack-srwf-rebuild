/* Compile with the candidate's MIPS-I flags and header include order.
 * Read .rodata; this object is not linked into the game. */
#include <stddef.h>
#include "common_player_v2.h"
const unsigned srwf_player_layout[]={
 offsetof(struct lp2_player,base.layer.dropped),
 offsetof(struct lp2_player,base.layer.stolen),
 offsetof(struct lp2_player,base.clock.last_tick),
 offsetof(struct lp2_player,base.clock.loops),
 offsetof(struct lp2_player,base.clock.id),
 offsetof(struct lp2_player,base.layer.notes),
 offsetof(struct lp2_player,base.clock.gates),
 sizeof(struct sln_note),sizeof(struct slc_gate)
};
