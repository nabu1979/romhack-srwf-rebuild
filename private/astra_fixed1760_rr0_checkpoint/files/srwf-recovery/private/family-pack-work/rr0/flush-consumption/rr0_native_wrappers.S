/* ISOLATED hook candidate. Patch only authenticated original scalar JALs:
 * 0x800FA9BC -> flush wrapper; delay0x0000B821 retained.
 * 0x800FE088 AND0x800FE0A8 -> emit wrapper; delay0x00A22825 retained.
 * All original instructions execute once; no new SPU stores or extra Flush.
 * O32 homes, incoming args, GP, v0/v1 native outputs, s-register ABI preserved.
 * Caller can arrive SPmod8=4: align frame before calling resident C.
 */
.set noreorder
.text
.globl rra_native_flush_wrapper
.ent rra_native_flush_wrapper
rra_native_flush_wrapper:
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
 jal rra_wrap_enter
 nop
 lw $a0,40($sp)
 lw $a1,44($sp)
 lw $a2,48($sp)
 lw $a3,52($sp)
 lw $gp,56($sp)
 nop
 jal 0x800fdcc8
 nop
 sw $v0,32($sp)
 sw $v1,36($sp)
 jal rra_wrap_leave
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
.end rra_native_flush_wrapper
.globl rra_native_emit_wrapper
.ent rra_native_emit_wrapper
rra_native_emit_wrapper:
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
 jal rra_wrap_emit
 nop
 lw $a0,40($sp)
 lw $a1,44($sp)
 lw $a2,48($sp)
 lw $a3,52($sp)
 lw $gp,56($sp)
 nop
 jal 0x800fe478
 nop
 lw $gp,56($sp)
 lw $ra,60($sp)
 lw $t0,64($sp)
 nop
 move $sp,$t0
 jr $ra
 nop
.end rra_native_emit_wrapper
