#include "common_player_v2.h"
#include <stddef.h>
char off_paused[offsetof(struct lp2_player,base.paused)+1];
char off_active[offsetof(struct lp2_player,base.active)+1];
char off_fault[offsetof(struct lp2_player,base.fault)+1];
