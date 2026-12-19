/* Reconstructed native-to-C ABI veneers; not installed in a game image.
 * Original PS F callers can enter with SP mod8 == 4. Establish an O32-aligned
 * private frame, retain the 16-byte outgoing argument home, then restore the
 * exact incoming SP and native fixed GP. All covered entries take <=4 args.
 * The _impl functions and the original allocator/tick outer trampolines must
 * be linked by a separately verified integration. No hook addresses here. */
.set noreorder
.set noat
.text
.align 2
.macro NATIVE_ENTRY name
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
NATIVE_ENTRY srwf_psf_init
NATIVE_ENTRY srwf_psf_all_key_off
NATIVE_ENTRY srwf_psf_play
NATIVE_ENTRY srwf_psf_volume
NATIVE_ENTRY srwf_psf_stop
NATIVE_ENTRY srwf_psf_close
NATIVE_ENTRY srwf_psf_pause
NATIVE_ENTRY srwf_psf_resume
NATIVE_ENTRY srwf_native_tick_dispatch
NATIVE_ENTRY srwf_native_alloc_observe
