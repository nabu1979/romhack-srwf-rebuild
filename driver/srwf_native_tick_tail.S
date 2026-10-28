/* PSF SLPS_017.27 guarded tail trampoline; not installed into any game image.
 * Hook ONLY 800fabb0..800fabb7 after successful non-reentrant tick processing.
 * The normal native Flush already ran at tick entry; queued changes flush NEXT
 * tick, just like original SEQ notes. Do not add a second global Flush here.
 * Link supplies srwf_native_tick_dispatch(void), O32, freestanding/non-PIC.
 * Native tick's 56-byte frame remains intact. Dispatch must obey callee-saved
 * registers, return normally, avoid blocking, and never reenter sound tick.
 */
.set noreorder
.set noat
.text
.align 2
.globl srwf_native_tick_tail
.ent srwf_native_tick_tail
srwf_native_tick_tail:
    addiu $sp,$sp,-32
    sw $ra,28($sp)
    sw $gp,24($sp)
    jal srwf_native_tick_dispatch
    nop
    lw $gp,24($sp)
    lw $ra,28($sp)
    addiu $sp,$sp,32
    /* Exactly replay displaced native busy unlock. */
    lui $at,0x8015
    sw $zero,0x01ec($at)
    /* Original epilogue reloads all saved s-registers and original caller RA. */
    j 0x800fabb8
    nop
.end srwf_native_tick_tail
