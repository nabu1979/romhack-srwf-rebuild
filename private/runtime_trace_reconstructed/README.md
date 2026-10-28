# Reconstructed trace-only prototype (2026-10-28)

This is a NEW reconstruction, not recovery of the lost previous diagnostic.
Production / accepted media remain untouched. No RAM export, runtime log, extra
IRQ, global Flush, timer count/MODE reads, audio command, or game data upload.

- `trace_codegen.py`: self-authored MIPS instruction generator. Two entrypoints:
  original busy branch and accepted resident tail chain. Preserves all GPR and
  HI/LO; dynamically aligns scratch SP; maximum extra stack 180 bytes. Original
  native branch and store delay slot replayed once. Tail chains unchanged.
- Busy==1 arms recording. Up to 128 entries (site, busy RAM, dispatch RAM, CP0 SR).
  At capacity stops recording, no wrap or write past buffer. Reads no MMIO.
- Code 0x8020B000..0x8020B3A0; metadata at B3C0; 2KiB buffer B400..BC00.
  Separate 4KiB candidate extension. Existing 0xB000 resident prefix is not edited.
- `test_trace.py`: 256 synthetic MIPS scenarios. Both SP alignments, busy 0/1,
  gate unarmed/armed, count 0/1/127/128, four randomized register sets; branch,
  write bounds, load delays, GPR, HI/LO, stack and no-MMIO assertions. CP0 SR is
  modeled, not measured. This is not DuckStation or hardware execution evidence.
- `checked_generate` refuses unknown original SHA, wrong resident length/hash,
  wrong accepted tail-chain hook, or incompatible native tail preimages.

The original executable, v007 baseline and separate diagnostic media have now been reconstructed and hash-checked. See the recovery and runtime interpretation below; the normal tail busy flag is not evidence of a busy-entry collision.

Original repo restored at commit365af1d4b5858eb97eb056c84a66566993a0c7e4 with
Git blob identity checks. v007 notebook payload restored separately at
../../../../srwf-recovery/code-only-v007/srwf-work, ZIP SHA256
0079b4feadbaace7ca761b5c8f47158fd4ecb6dc5db4894f94fb3c414ac4ce6c.

## Subsequent recovery completed

- chdman 0.276 Debian official package now available via workspace-local wrapper
  `srwf-recovery/tools/chdman`; system install was not used. InRelease signatures
  verified against OS Debian archive keyring; index and both package SHA256s
  matched. Only missing dependency libutf8proc3 extracted alongside it.
- v006 CHD decoded raw SHA ab412f68442feb1f5483ab60a940b4c3669c4b1eb3f37d116bc9fcef3f7cd5f6.
- Original executable SHA/preimages verified. Real branch is BEQ v0,v1
  0x10430082, delay 0xafb00010; synthetic tests rerun with those exact words.
- Reconstructed private data from v006; original pre-v007 voice_shadow source
  890ba8ea0e3eb457acc6fe550d850ee606006fe1 plus existing Zig reproduces entire
  v006 resident exactly, then current v007 source reproduces entire v007 resident
  exactly. No inferred offsets were accepted without full-image hash match.
- Rebuilt wrappers also match original v006/v007 hashes, then complete v007 raw
  matches 08f1d612f09923b62d5af3730b1dd7cee7221736db3e3659a67e530786377fb9.
- Separate trace candidate adds4096B only to v007 resident. Coldboot media raw
  708e7661c8ce7bfea88ed0dc79965812dfa669b53de0783fcdd1f7e68ce9c616.
  Original EXE/BGM/CDDA remain unchanged.26 sectors differ from v006, verified
  entire output after write. Loader13 failure-matrix cases passed (synthetic
  BIOS/CRC stubs, not runtime). GUI owner received paths for real coldboot test.

Current remaining gate: real runtime GUI validation and meaningful busy event
observation. Dispatch scalar is not an absolute clock. Reentrant recording races
and callback coverage require runtime interpretation; this is not new cadence
safety proof. No captured state/RAM files are exported by this prototype.
