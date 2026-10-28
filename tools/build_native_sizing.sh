#!/bin/sh
# Existing compiler only. This links a SIZE PROBE, never a deployable image.
set -eu
: "${ZIG:?set path to existing approved Zig compiler}"
OUT=private/native_sizing
mkdir -p "$OUT"
export ZIG_LOCAL_CACHE_DIR="$PWD/private/zig-cache" ZIG_GLOBAL_CACHE_DIR="$PWD/private/zig-global-cache"
for name in srwf_trial_player srwf_native_voice srwf_owned_voice srwf_voice_lease srwf_voice_shadow srwf_stream_player srwf_score_stream srwf_freestanding state_budget; do
 "$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float -ffreestanding -fno-builtin -fno-stack-protector -Os -G0 -mno-abicalls -fno-pic -fno-unwind-tables -fno-asynchronous-unwind-tables -Idriver -c "driver/$name.c" -o "$OUT/$name.o"
done
for name in srwf_native_tick_tail srwf_native_alloc_exit; do
 "$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -c "driver/$name.S" -o "$OUT/$name.o"
done
"$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float -ffreestanding -fno-builtin -Os -G0 -mno-abicalls -fno-pic -Idriver -c private/native_trial_data/srwf_trial_data.c -o "$OUT/tables.o"
"$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float -nostdlib -Wl,-e,srwf_native_tick_dispatch -Wl,-T,driver/link/sizing.ld "$OUT"/*.o -o "$OUT/payload_layout.elf"
size "$OUT/payload_layout.elf"
nm -u "$OUT/payload_layout.elf"
