/* Native three-argument Play ABI: preserve caller fixed GP across freestanding
 * C code that may allocate $gp as a temporary. Original args a0..a2 untouched.
 * O32 16-byte outgoing home plus RA/GP saves, aligned frame24. */
.set noreorder
.set noat
.text
.align 2
.globl srwf_psf_play
.ent srwf_psf_play
srwf_psf_play:
 addiu $sp,$sp,-24
 sw $ra,20($sp)
 sw $gp,16($sp)
 jal srwf_psf_play_impl
 nop
 lw $gp,16($sp)
 lw $ra,20($sp)
 addiu $sp,$sp,24
 jr $ra
 nop
.end srwf_psf_play
