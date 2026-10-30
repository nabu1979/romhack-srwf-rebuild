/* Private diagnostic observation only. Native KeyOn has completed all tone
 * assignments. Preserve original mask s2 and native ABI; callback only latches
 * foreign same-VAB lifetime hazards using epochs captured by existing allocator
 * observer. Replay displaced v0=mask and RA load, then original epilogue. */
.set noreorder
.set noat
.text
.globl srwf_rr0_keyon_exit
.ent srwf_rr0_keyon_exit
srwf_rr0_keyon_exit:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-56
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,48($sp)
 sw $gp,44($sp)
 sw $v1,40($sp)
 sw $ra,36($sp)
 mfhi $t0
 sw $t0,32($sp)
 mflo $t0
 sw $t0,28($sp)
 addu $a0,$s2,$zero
 jal srwf_rr0_keyon_seen_impl
 nop
 lw $t0,32($sp)
 lw $t1,28($sp)
 mthi $t0
 mtlo $t1
 lw $gp,44($sp)
 lw $v1,40($sp)
 lw $ra,36($sp)
 lw $t0,48($sp)
 nop
 addu $sp,$t0,$zero
 /* Original two displaced words, exactly once. */
 addu $v0,$s2,$zero
 lw $ra,0x144($sp)
 j 0x800fef78
 nop
.end srwf_rr0_keyon_exit
