#ifndef SRWF_RESIDENT_BANK_INTERNAL_H
#define SRWF_RESIDENT_BANK_INTERNAL_H
#include "resident_bank.h"
/* Player-private entry while its existing workspace busy lease is held. This
 * still performs every ticket/selected check; there is no skip-validation flag. */
int sr_resident_validate_selected_locked(struct lp_workspace *,const struct sr_resident_ticket *,
 const struct lp_player *,const struct sr_bank *,const struct sr_song *,
 const struct lp_assets *,uint32_t,uint32_t,struct sr_resident_entry *);
#endif
