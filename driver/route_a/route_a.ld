ENTRY(ra_init)
SECTIONS {
  . = 0x80200000;
  /* Sacrificial guard page at the aux base.  In the Wine
   * harness a word at base+0x44 is overwritten with 2 within
   * the first ticks after init (before any Play), which
   * removed sra_start's frame allocation when .text started
   * at the base and froze the title (TRIAL09, section 27).
   * The writer is not identified; keeping code one page in
   * absorbs a fixed-address early write at the base.  The
   * text-word diagnostics stay in to detect recurrence. */
  .guard : {
    . += 0x1000;
  }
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
