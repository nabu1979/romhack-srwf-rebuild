#!/bin/sh
# Private size/instruction-model probe only. Not an installation/media builder.
set -eu
: "${ZIG:?set existing approved Zig compiler path}"
OUT=private/layer_adapter_probe
mkdir -p "$OUT"
export ZIG_LOCAL_CACHE_DIR="$PWD/private/zig-cache" ZIG_GLOBAL_CACHE_DIR="$PWD/private/zig-global-cache"
cat > "$OUT/probe.ld" <<'LD'
SECTIONS { . = 0x80380000; .text : { *(.text*) } .rodata : { *(.rodata*) }
.data : { *(.data*) } . = ALIGN(16); .bss : { *(.bss*) *(COMMON) }
/DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) } }
LD
objects=""
for name in srwf_layer_native srwf_layer_clock srwf_layer_stream srwf_source_tempo srwf_release_tail srwf_native_voice srwf_owned_voice srwf_voice_shadow srwf_voice_lease srwf_freestanding test_layer_adapter_probe; do
 "$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float \
  -ffreestanding -fno-builtin -fno-stack-protector -fno-sanitize=all -Os -G0 \
  -mno-abicalls -fno-pic -fno-unwind-tables -fno-asynchronous-unwind-tables \
  -Idriver -c "driver/$name.c" -o "$OUT/$name.o"
 objects="$objects $OUT/$name.o"
done
# Word splitting of this controlled list is intentional.
"$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float -nostdlib \
 -Wl,-e,probe_init -Wl,-T,"$OUT/probe.ld" $objects -o "$OUT/probe.elf"
nm -n "$OUT/probe.elf" > "$OUT/symbols.txt"
size "$OUT/probe.elf"
