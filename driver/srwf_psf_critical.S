/* Avoid entering BIOS syscall recursively from an already masked callback. */
.set noreorder
.text
.globl srwf_psf_enter_critical
.ent srwf_psf_enter_critical
srwf_psf_enter_critical:
 mfc0 $v0,$12
 nop
 andi $v0,$v0,0x401
 xori $v0,$v0,0x401
 bne $v0,$zero,1f
 nop
 j 0x8010f68c
 nop
1:
 jr $ra
 move $v0,$zero
.end srwf_psf_enter_critical
