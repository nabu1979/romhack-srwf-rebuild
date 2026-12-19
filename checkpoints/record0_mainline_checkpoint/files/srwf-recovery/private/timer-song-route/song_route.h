#ifndef SONG_ROUTE_H
#define SONG_ROUTE_H
#include <stdint.h>
#include "srwf_layer_profile.h"
#include "srwf_score_stream.h"
enum sr_kind { SR_LEGACY_V1=1, SR_LAYER_V2=2 };
enum sr_result { SR_NATIVE=0, SR_SELECTED=1, SR_INVALID=-1, SR_BUSY=-2 };
/* All referenced storage is immutable for the entire bank lifetime. This first
 * implementation pins a static resident bank; it does not implement I/O/unload. */
struct sr_song {
 uint16_t route_id,kind,programs,samples;
 const uint8_t *score;uint32_t score_size;
 const struct slp_profile *profile;
 const struct sfl_region *regions;uint32_t region_count;
};
struct sr_bank {const struct sr_song *songs;uint32_t count;};
struct sr_selection {const struct sr_bank *bank;const struct sr_song *song;uint32_t generation;uint8_t pinned;};
/* Stream syntax and profile structure validation, not every event/keyfit or
 * audible-equivalence proof. Asset hash validation belongs to build identity. */
int sr_validate(const struct sr_bank *);
/* Original 20-byte END-only SEQ + 8-byte marker, with no speculative cue map.
 * Native nonmarker content returns SR_NATIVE. Recognized malformed/unknown
 * custom markers return SR_INVALID rather than interpreting custom data native.
 * Legacy marker is accepted only for exact route31/legacy descriptor. */
int sr_resolve(const struct sr_bank *,const uint8_t *,uint32_t,const struct sr_song **);
/* Caller must have unbound/canceled the actual player and reconciled ownership
 * before release. This is lifetime bookkeeping, not proof of native retirement. */
int sr_pin(struct sr_selection *,const struct sr_bank *,const struct sr_song *);
int sr_release(struct sr_selection *,uint32_t generation,int retired);
#endif
