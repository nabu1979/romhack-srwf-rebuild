ENTRY(ra_init)
SECTIONS {
  . = 0x80200000;
  .text : { *(.text*) }
  .rodata : { *(.rodata*) }
  .data : { *(.data*) }
  .got : { *(.got*) }
  . = ALIGN(16);
  __bss_start = .;
  .bss : { *(.bss*) *(COMMON) }
  . = ALIGN(16);
  __bss_end = .;
  /* .ras payload(s), incbin'ed by the private build; not zeroed. */
  .rapayload : {
    __ra_payload_start = .;
    *(.rapayload)
    . = ALIGN(16);
    __ra_payload_end = .;
  }
  /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) }
  ASSERT(__ra_payload_end <= 0x80600000, "route A resident+payload exceeds 4MiB loader contract")
}
