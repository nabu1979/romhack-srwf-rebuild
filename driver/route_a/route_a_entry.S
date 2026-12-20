/* Route A entry veneers and native-call boundaries.
 * Native callers may enter with SP mod 8 == 4; establish an aligned
 * private frame, preserve GP/RA, restore exact incoming SP.
 * Native callees require the target's fixed GP.  All native
 * addresses come from the generated route_a_config.h (RA_ADDR_*,
 * tools/route_a_targets.py): Final by default, F with --target f. */
#include "route_a_addresses.h"
.set noreorder
.set noat
.text
.align 2

.macro RA_ENTRY name
.globl \name
.ent \name
\name:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-32
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,24($sp)
 sw $ra,20($sp)
 sw $gp,16($sp)
 jal \name\()_impl
 nop
 lw $gp,16($sp)
 lw $ra,20($sp)
 lw $t0,24($sp)
 nop
 addu $sp,$t0,$zero
 jr $ra
 nop
.end \name
.endm

RA_ENTRY ra_init
RA_ENTRY ra_play
RA_ENTRY ra_stop
RA_ENTRY ra_close
RA_ENTRY ra_pause
RA_ENTRY ra_resume
RA_ENTRY ra_fade_out
RA_ENTRY ra_fade_in
RA_ENTRY ra_volume
RA_ENTRY ra_all_key_off
RA_ENTRY ra_movie_play
RA_ENTRY ra_save_silent
RA_ENTRY ra_directory_silent

/* Flush wrapper: hook replaces jal 0x80102aec at 0x800ff7e0 inside
 * SsSeqCalledTbyT.  Run native Flush with native GP, then the
 * reserved-bit fix, preserving args and v0/v1. */
.globl ra_flush_wrapper
.ent ra_flush_wrapper
ra_flush_wrapper:
 move $t0,$sp
 addiu $sp,$sp,-80
 li $t1,-8
 and $sp,$sp,$t1
 sw $t0,64($sp)
 sw $ra,60($sp)
 sw $gp,56($sp)
 sw $a0,40($sp)
 sw $a1,44($sp)
 sw $a2,48($sp)
 sw $a3,52($sp)
 li $gp,RA_ADDR_GP
 jal RA_ADDR_NATIVE_FLUSH
 nop
 sw $v0,32($sp)
 sw $v1,36($sp)
 jal ra_flush_fix_impl
 nop
 lw $v0,32($sp)
 lw $v1,36($sp)
 lw $gp,56($sp)
 lw $ra,60($sp)
 lw $t0,64($sp)
 nop
 move $sp,$t0
 jr $ra
 nop
.end ra_flush_wrapper

/* Tick tail: jump hook at 0x800ff9d4 displaces the native busy
 * unlock (lui $at,0x8015 / sw $zero,0x3b84($at)); poll/refill first,
 * replay the unlock exactly, return to 0x800ff9dc epilogue. */
.globl ra_tick_tail
.ent ra_tick_tail
ra_tick_tail:
 addiu $sp,$sp,-32
 sw $ra,28($sp)
 sw $gp,24($sp)
 jal ra_tick_impl
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 li $at,RA_ADDR_TICK_UNLOCK
 sw $zero,0($at)
 j RA_ADDR_TICK_RESUME
 nop
.end ra_tick_tail

.macro RA_NATIVE name, target
.globl \name
.ent \name
\name:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 li $gp,RA_ADDR_GP
 jal \target
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
.end \name
.endm

RA_NATIVE ra_native_leave, RA_ADDR_NATIVE_LEAVE
RA_NATIVE ra_native_play, RA_ADDR_NATIVE_PLAY
RA_NATIVE ra_native_stop, RA_ADDR_NATIVE_STOP
RA_NATIVE ra_native_close, RA_ADDR_NATIVE_CLOSE
RA_NATIVE ra_native_pause, RA_ADDR_NATIVE_PAUSE
RA_NATIVE ra_native_resume, RA_ADDR_NATIVE_RESUME
RA_NATIVE ra_native_crescendo, RA_ADDR_NATIVE_CRESCENDO
RA_NATIVE ra_native_decrescendo, RA_ADDR_NATIVE_DECRESCENDO
RA_NATIVE ra_native_volume, RA_ADDR_NATIVE_VOLUME
RA_NATIVE ra_native_all_key_off, RA_ADDR_NATIVE_ALL_KEY_OFF
RA_NATIVE ra_native_spu_malloc, RA_ADDR_NATIVE_SPU_MALLOC
RA_NATIVE ra_native_spu_free, RA_ADDR_NATIVE_SPU_FREE
RA_NATIVE ra_native_movie, RA_ADDR_NATIVE_MOVIE
RA_NATIVE ra_native_save, RA_ADDR_NATIVE_SAVE
/* SYS file load / expand VM handlers (section 52): load reads
 * the file selected by the state byte at *(0x80147900)+1 low
 * nibble (0 = SYS) into 0x801c0000 and verifies the checksum.
 * The boot path reads only the saved sound bit from that
 * buffer; expand (whole game-state copy) is no longer called
 * at the title, the wrapper stays for reference. */
RA_NATIVE ra_native_sys_load, RA_ADDR_NATIVE_SYS_LOAD
RA_NATIVE ra_native_sys_expand, RA_ADDR_NATIVE_SYS_EXPAND

/* Directory entry 0x80058dc8 is jump-hooked; its displaced prologue
 * is addiu $sp,$sp,-64 / move $a2,$a0, body continues 0x80058dd0. */
.globl ra_native_directory
.ent ra_native_directory
ra_native_directory:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 li $gp,RA_ADDR_GP
 jal 1f
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
1:
 addiu $sp,$sp,-64
 move $a2,$a0
 j RA_ADDR_DIRECTORY_RESUME
 nop
.end ra_native_directory

/* Enter critical section only if interrupts are currently enabled
 * (same contract as srwf_psf_enter_critical): returns 1 when the
 * caller must pair with ra_native_leave, 0 when already masked. */
.globl ra_native_enter
.ent ra_native_enter
ra_native_enter:
 mfc0 $v0,$12
 nop
 andi $v0,$v0,0x401
 xori $v0,$v0,0x401
 bne $v0,$zero,1f
 nop
 j RA_ADDR_NATIVE_ENTER
 nop
1:
 jr $ra
 move $v0,$zero
.end ra_native_enter

/* CD driver step as a subroutine: entry 0x8005c200 is jump-hooked
 * by ra_cd_driver; replay its displaced prologue and continue at
 * 0x8005c204, like ra_native_directory.  Used by the sync-read
 * wait to advance the queue while the main thread is spinning in
 * it (otherwise our in-flight chunk can never complete). */
.globl ra_native_cd_driver_step
.ent ra_native_cd_driver_step
ra_native_cd_driver_step:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 li $gp,RA_ADDR_GP
 jal 1f
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
1:
 addiu $sp,$sp,-0x78
 j RA_ADDR_CD_DRIVER_RESUME
 nop
.end ra_native_cd_driver_step

RA_NATIVE ra_native_cd_queue, RA_ADDR_NATIVE_CD_QUEUE
RA_NATIVE ra_native_cd_slot_done, RA_ADDR_NATIVE_CD_SLOT_DONE
/* BGM manager command enqueue (one command word in $a0). */
RA_NATIVE ra_native_enqueue, RA_ADDR_NATIVE_ENQUEUE

/* Sound-select / options generation entry hooks: jump hooks
 * displace the prologue addiu; the veneer records which screen
 * is being generated (SELECT toggle is live only in the sound
 * select; SELECT toggle removed), replays the addiu and
 * continues at entry+4.  Args
 * are preserved; generation return values are untouched. */
.macro RA_SCREEN_ENTER name, impl, framesize, resume
.globl \name
.ent \name
\name:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-48
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,40($sp)
 sw $ra,36($sp)
 sw $gp,32($sp)
 sw $a0,16($sp)
 sw $a1,20($sp)
 sw $a2,24($sp)
 sw $a3,28($sp)
 jal \impl
 nop
 lw $a0,16($sp)
 lw $a1,20($sp)
 lw $a2,24($sp)
 lw $a3,28($sp)
 lw $gp,32($sp)
 lw $ra,36($sp)
 lw $t0,40($sp)
 nop
 addu $sp,$t0,$zero
 addiu $sp,$sp,-\framesize
 j \resume
 nop
.end \name
.endm

RA_SCREEN_ENTER ra_sound_select_enter, ra_sound_select_enter_impl, 32, RA_ADDR_SOUND_SELECT_RESUME
RA_SCREEN_ENTER ra_options_enter, ra_options_enter_impl, 72, RA_ADDR_OPTIONS_RESUME

/* Pad input update wrapper: jump hook at 0x800560c0 displaces
 * addiu $sp,$sp,-24.  Call the native body as a subroutine,
 * then run the SELECT-toggle screen re-entry injection so
 * the injected pressed bits are seen by the menu VM in the
 * same frame (injecting from the CD driver entry was
 * overwritten by the next input update, TRIAL30). */
.globl ra_input_update
.ent ra_input_update
ra_input_update:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-48
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,40($sp)
 sw $ra,36($sp)
 sw $gp,32($sp)
 sw $a0,16($sp)
 sw $a1,20($sp)
 sw $a2,24($sp)
 sw $a3,28($sp)
 jal 1f
 nop
 jal ra_input_inject_impl
 nop
 lw $a0,16($sp)
 lw $a1,20($sp)
 lw $a2,24($sp)
 lw $a3,28($sp)
 lw $gp,32($sp)
 lw $ra,36($sp)
 lw $t0,40($sp)
 nop
 addu $sp,$t0,$zero
 jr $ra
 nop
1:
 addiu $sp,$sp,-24
 j RA_ADDR_INPUT_RESUME
 nop
.end ra_input_update

/* Sync-read wait hook (PoC-B): jump hook at 0x8005a6ac displaces
 * addiu $sp,$sp,-0x28.  The native synchronous read returns -1
 * unless the CD queue is fully idle, and some callers ignore the
 * result, so a resident chunk in flight could silently drop a
 * native load.  Wait (bounded) for our own chunk only, preserving
 * all argument registers and stack arguments, then replay the
 * displaced prologue and continue at 0x8005a6b0. */
.globl ra_sync_read
.ent ra_sync_read
ra_sync_read:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-48
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,40($sp)
 sw $ra,36($sp)
 sw $gp,32($sp)
 sw $a0,16($sp)
 sw $a1,20($sp)
 sw $a2,24($sp)
 sw $a3,28($sp)
 jal ra_sync_wait_impl
 nop
 lw $a0,16($sp)
 lw $a1,20($sp)
 lw $a2,24($sp)
 lw $a3,28($sp)
 lw $gp,32($sp)
 lw $ra,36($sp)
 lw $t0,40($sp)
 nop
 addu $sp,$t0,$zero
 addiu $sp,$sp,-0x28
 j RA_ADDR_SYNC_READ_RESUME
 nop
.end ra_sync_read

/* CD driver entry hook (TRIAL09): jump hook at 0x8005c200
 * displaces addiu $sp,$sp,-0x78.  Drive the stream loader in
 * main context just before the native driver step; replay the
 * displaced prologue and continue at 0x8005c204.  No args. */
.globl ra_cd_driver
.ent ra_cd_driver
ra_cd_driver:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-48
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,40($sp)
 sw $ra,36($sp)
 sw $gp,32($sp)
 jal ra_cd_drive_impl
 nop
 lw $gp,32($sp)
 lw $ra,36($sp)
 lw $t0,40($sp)
 nop
 addu $sp,$t0,$zero
 addiu $sp,$sp,-0x78
 j RA_ADDR_CD_DRIVER_RESUME
 nop
.end ra_cd_driver
