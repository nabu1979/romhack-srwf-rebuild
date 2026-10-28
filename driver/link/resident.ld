ENTRY(srwf_psf_init)
SECTIONS {
 . = 0x80200000;
 .text : { *(.text*) }
 .rodata : { *(.rodata*) }
 .data : { *(.data*) }
 .got : { *(.got*) }
 . = ALIGN(16); __bss_start = .;
 .bss : { *(.bss*) *(COMMON) }
 . = ALIGN(16); __bss_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) }
}
