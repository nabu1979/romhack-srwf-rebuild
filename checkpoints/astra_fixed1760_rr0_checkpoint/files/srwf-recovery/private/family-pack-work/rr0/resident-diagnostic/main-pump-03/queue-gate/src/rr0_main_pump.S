/* Pinned F GAME MAIN entry0x80054308/0C, never the SPU IRQ/library entry.
 * Original callback is registered as0x80054308; leave that pointer unchanged.
 * Replay displaced prologue once, return original outputs/GP/HI/LO exactly.
 * Incoming public SP may be0 or4 mod8; all resident C calls are8-aligned. */
.set noreorder
.text
.globl rmp_native_main_wrapper
.ent rmp_native_main_wrapper
rmp_native_main_wrapper:
 move $t0,$sp
 addiu $sp,$sp,-96
 li $t1,-8
 and $sp,$sp,$t1
 sw $t0,80($sp)
 sw $ra,76($sp)
 sw $gp,72($sp)
 sw $v1,36($sp)
 sw $a0,40($sp)
 sw $a1,44($sp)
 sw $a2,48($sp)
 sw $a3,52($sp)
 mfhi $t1
 mflo $t2
 sw $t1,56($sp)
 sw $t2,60($sp)
 move $a0,$zero
 jal rmp_main_service
 nop
 sw $v0,68($sp)
 lw $a0,40($sp)
 lw $a1,44($sp)
 lw $a2,48($sp)
 lw $a3,52($sp)
 lw $gp,72($sp)
 lw $t1,56($sp)
 lw $t2,60($sp)
 mthi $t1
 mtlo $t2
 lw $t0,68($sp)
 nop
 bne $t0,$zero,rmp_main_blocked
 nop
 jal rmp_native_main_original
 nop
 b rmp_main_finished
 nop
rmp_main_blocked:
 move $v0,$zero
 lw $v1,36($sp)
 nop
rmp_main_finished:
 sw $v0,32($sp)
 sw $v1,36($sp)
 mfhi $t1
 mflo $t2
 sw $t1,56($sp)
 sw $t2,60($sp)
 li $a0,1
 jal rmp_main_service
 nop
 lw $v0,32($sp)
 lw $v1,36($sp)
 lw $gp,72($sp)
 lw $ra,76($sp)
 lw $t1,56($sp)
 lw $t2,60($sp)
 mthi $t1
 mtlo $t2
 lw $t0,80($sp)
 nop
 move $sp,$t0
 jr $ra
 nop
.end rmp_native_main_wrapper
.globl rmp_native_main_original
.ent rmp_native_main_original
rmp_native_main_original:
 addiu $sp,$sp,-24
 lui $v0,0x8014
 j 0x80054310
 nop
.end rmp_native_main_original
