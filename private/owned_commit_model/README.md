# Unconnected owned-only SPU commit candidate

2026-10-28. This is a local model, not an installed game change. Original executable SHA-256: `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.

`native_flush.py` executes original F Flush instructions at 0x800FDCC8 against synthetic RAM and a fake SPU register bank. No RAM export or live MMIO inspection is used. `owned_commit.c` uses existing lease/shadow/stop-tail epoch guards and an explicit write sink. It commits only the authorized voice's dirty fields and KON/KOF bit, leaving foreign voice state and pending bits intact. The caller must hold a verified common allocator/Flush exclusion boundary. The sink must be infallible and nonreentrant.

## Reproduce

From recovered repository root, build the host fixture:

```
gcc -std=c99 -Wall -Wextra -Werror -fPIC -shared -Idriver -Iprivate/owned_commit_model private/owned_commit_model/owned_commit.c private/owned_commit_model/probe.c driver/srwf_voice_lease.c driver/srwf_voice_shadow.c driver/srwf_owned_voice.c driver/srwf_release_tail.c -o private/owned_commit_model/probe.so
python3 private/owned_commit_model/test_commit.py
```

Place the hash-verified original EXE at the local path expected by `native_flush.py`; it is never included in this source-only set. Python/native model paths currently target this recovery workspace. Do not publish the original or build outputs.

## Evidence and limits

- 128 voice/dirty-mask combinations agree with original Flush field writes.
- Foreign record/shadow/dirty/pending bits remain exact. The next original Flush does not repeat own ADSR/fields or KON.
- Sixteen distinct KON/KOF trigger combinations agree; no own trigger is repeated by the next native Flush.
- Nine rejection cases produce no partial write: stolen lease, cancel, session change, owner change, two auto-update records, unknown dirty flag, EON change, noise change.
- Six release cases cover final owned KOF and rejection after reassignment.
- MIPS-I cross-compilation succeeds with the already installed Zig 0.16.0. LLVM warns that MIPS-I support is experimental; compilation is not runtime validation.
- EON/noise changes are deliberately rejected until authoritative committed-mode tracking exists. Pending shadow alone is insufficient.
- Hardware trigger spacing, short-note audibility, live exclusion, bounded high-rate execution and all-song compatibility are NOT established.
- No timer, IRQ or production build is changed. Do not connect at 501 Hz merely because the host model passes.

Next evidence needed: a safe existing scheduling/queue bridge and bounded exclusive commit cost; native global-mode synchronization; short-note hardware behavior. Timer census currently proves no unused timer resource.
