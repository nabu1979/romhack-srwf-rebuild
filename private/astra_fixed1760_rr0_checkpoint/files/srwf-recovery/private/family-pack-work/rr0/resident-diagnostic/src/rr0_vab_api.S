.set noreorder
.set noat
.text
.globl srwf_psf_vab_close
.ent srwf_psf_vab_close
srwf_psf_vab_close:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-32
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,24($sp)
 sw $ra,20($sp)
 sw $gp,16($sp)
 jal srwf_psf_vab_close_impl
 nop
 lw $gp,16($sp)
 lw $ra,20($sp)
 lw $t0,24($sp)
 nop
 addu $sp,$t0,$zero
 jr $ra
 nop
.end srwf_psf_vab_close
.globl f_native_vab_close
.ent f_native_vab_close
f_native_vab_close:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 lui $gp,0x8014
 ori $gp,$gp,0x5184
 jal 0x80101738
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
.end f_native_vab_close
.globl srwf_psf_vab_open
.ent srwf_psf_vab_open
srwf_psf_vab_open:
 addu $t0,$sp,$zero
 addiu $sp,$sp,-32
 addiu $t1,$zero,-8
 and $sp,$sp,$t1
 sw $t0,24($sp)
 sw $ra,20($sp)
 sw $gp,16($sp)
 jal srwf_psf_vab_open_impl
 nop
 lw $gp,16($sp)
 lw $ra,20($sp)
 lw $t0,24($sp)
 nop
 addu $sp,$t0,$zero
 jr $ra
 nop
.end srwf_psf_vab_open
.globl f_native_vab_open
.ent f_native_vab_open
f_native_vab_open:
 addiu $sp,$sp,-32
 sw $gp,24($sp)
 sw $ra,28($sp)
 lui $gp,0x8014
 ori $gp,$gp,0x5184
 jal 0x80101b38
 nop
 lw $gp,24($sp)
 lw $ra,28($sp)
 addiu $sp,$sp,32
 jr $ra
 nop
.end f_native_vab_open
