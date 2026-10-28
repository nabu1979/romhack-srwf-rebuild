/* Uninstalled allocator exit observer. Replaces guarded 800ff4c0..4c7.
 * Original return index=(t3&255); preserve caller scratch and HI/LO across C.
 * Every success below configured voice count (<=24) observes before caller
 * writes owner/state. Failure indices must NOT gain an epoch.
 */
.set noreorder
.set noat
.text
.align 2
.globl srwf_native_alloc_exit
.ent srwf_native_alloc_exit
srwf_native_alloc_exit:
    addiu $sp,$sp,-104
    sw $at,16($sp)
    sw $v1,20($sp)
    sw $a0,24($sp)
    sw $a1,28($sp)
    sw $a2,32($sp)
    sw $a3,36($sp)
    sw $t0,40($sp)
    sw $t1,44($sp)
    sw $t2,48($sp)
    sw $t3,52($sp)
    sw $t4,56($sp)
    sw $t5,60($sp)
    sw $t6,64($sp)
    sw $t7,68($sp)
    sw $t8,72($sp)
    sw $t9,76($sp)
    sw $gp,80($sp)
    sw $ra,84($sp)
    mfhi $t0
    sw $t0,88($sp)
    mflo $t0
    sw $t0,92($sp)
    andi $a0,$t3,255
    lui $t0,0x8015
    lb $t0,0x1284($t0)
    nop
    blez $t0,1f
    nop
    sltu $t1,$a0,$t0
    beq $t1,$zero,1f
    nop
    sltiu $t1,$a0,24
    beq $t1,$zero,1f
    nop
    jal srwf_native_alloc_observe
    nop
1:
    lw $t0,88($sp)
    lw $t1,92($sp)
    mthi $t0
    mtlo $t1
    lw $at,16($sp)
    lw $v1,20($sp)
    lw $a0,24($sp)
    lw $a1,28($sp)
    lw $a2,32($sp)
    lw $a3,36($sp)
    lw $t0,40($sp)
    lw $t1,44($sp)
    lw $t2,48($sp)
    lw $t3,52($sp)
    lw $t4,56($sp)
    lw $t5,60($sp)
    lw $t6,64($sp)
    lw $t7,68($sp)
    lw $t8,72($sp)
    lw $t9,76($sp)
    lw $gp,80($sp)
    lw $ra,84($sp)
    addiu $sp,$sp,104
    jr $ra
    andi $v0,$t3,255
.end srwf_native_alloc_exit
