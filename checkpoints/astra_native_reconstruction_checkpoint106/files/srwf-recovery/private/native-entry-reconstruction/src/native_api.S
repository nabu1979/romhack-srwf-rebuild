/* C-to-original-engine boundaries. LLVM may use GP as a temporary in non-PIC
 * freestanding functions; original PS F callees require their fixed native GP.
 * Restore C GP on return. Outgoing fifth/sixth keyon arguments retain O32 homes. */
.set noreorder
.set noat
.text
.align 2
.macro ENGINE_CALL name, target, six=0
.globl \name
.ent \name
\name:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 .if \six
 lw $t0,48($sp)
 lw $t1,52($sp)
 sw $t0,16($sp)
 sw $t1,20($sp)
 .endif
 lui $gp,0x8014
 ori $gp,$gp,0x5184
 jal \target
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
.end \name
.endm
ENGINE_CALL f_native_enter, srwf_psf_enter_critical
ENGINE_CALL f_native_leave, 0x8010f69c
ENGINE_CALL f_native_keyon, 0x800fea48, 1
ENGINE_CALL f_native_all_key_off, 0x800fc1c8
ENGINE_CALL f_native_play, 0x800f9ea8
ENGINE_CALL f_native_volume, 0x800fbe08
ENGINE_CALL f_native_stop, 0x800fb898
ENGINE_CALL f_native_close, 0x800f72b4
ENGINE_CALL f_native_pause, 0x800f9e54
ENGINE_CALL f_native_resume, 0x800fa064
ENGINE_CALL f_native_ramp, 0x800fabe8
