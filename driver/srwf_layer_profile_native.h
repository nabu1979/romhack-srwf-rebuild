#ifndef SRWF_LAYER_PROFILE_NATIVE_H
#define SRWF_LAYER_PROFILE_NATIVE_H
#include "srwf_layer_profile.h"
#include "srwf_layer_native.h"
/* Experimental explicit bridge, never enables tail mode or installs hooks.
 * Profile and native mapping must reference the same immutable region ids.
 * Fresh/reset profile state is caller responsibility on a new track session.
 */
int slp_native_bind(struct sln_adapter *,struct snv_binding *,const struct sln_region *,uint32_t,
                    struct slp_state *,uint32_t generation);
#endif
