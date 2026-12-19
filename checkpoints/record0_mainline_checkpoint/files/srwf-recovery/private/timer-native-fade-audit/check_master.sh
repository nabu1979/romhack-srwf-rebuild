#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
D=srwf-recovery/private/timer-native-fade-audit
S=srwf-code-recovery/driver
W=srwf-recovery/private/timer-layer-player-workspace
R=srwf-recovery/private/timer-song-route
P=srwf-recovery/private/timer-layer-strict-policy
T=srwf-recovery/private/timer-layer-runtime-adapter
F=srwf-recovery/private/timer-record0-fade-candidate
CORE="$S/srwf_layer_native.c $S/srwf_layer_clock.c $S/srwf_layer_stream.c $S/srwf_source_tempo.c $F/srwf_native_voice_fade.c $S/srwf_owned_voice.c $S/srwf_voice_lease.c $S/srwf_voice_shadow.c $S/srwf_release_tail.c $S/srwf_layer_profile.c $S/srwf_layer_profile_native.c $S/srwf_score_stream.c"
SRC="$D/test_master_sync.c $T/layer_runtime.c $W/layer_player.c $R/song_route.c $P/layer_strict.c $CORE"
FLAGS="-std=c99 -Wall -Wextra -Werror -Wno-misleading-indentation -pedantic -I$S -I$W -I$R -I$P -I$T"
gcc $FLAGS $SRC -o $D/test_master
$D/test_master
gcc $FLAGS -fsanitize=address,undefined $SRC -o $D/test_master_sanitize
ASAN_OPTIONS=detect_leaks=0 $D/test_master_sanitize
