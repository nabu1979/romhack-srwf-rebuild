#include <stddef.h>
#include "common_player_v2.h"
char offset_active[offsetof(struct lp2_player,base.active)+1];
char offset_paused[offsetof(struct lp2_player,base.paused)+1];
char offset_fault[offsetof(struct lp2_player,base.fault)+1];
char offset_unbound[offsetof(struct lp2_player,base.unbound)+1];
char offset_stopped[offsetof(struct lp2_player,base.stopped)+1];
