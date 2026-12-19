# Independent bounded generation-guard review

2026-10-30 UTC. New generation module and actual changed resident glue only. No GUI, media, installation, repository or production action. Reviewed exact source hashes are in `generation-reviewed-source-hashes.json`.

## Verdict

**No additional concrete blocking safety defect observed after the saved-RRD generation fix.** This is a bounded source-level verdict for the explicit pinned-F title/menu diagnostic run profile, not adoption or runtime/WCET/audio approval.

## Independently executed checks

- The module's46 host assertion groups pass at O2 and with AddressSanitizer+UndefinedBehaviorSanitizer.
- An added independent test reuses the same bank ID, allocation address and header through three successful generic frees, verifies generation1→2→3→4 and clears only that bank's history/poison. Unrelated bank2 history/poison remains. Both normal and sanitized runs pass.
- The added test initially reused the parent's aged() helper, which assumes zero prior frees; its fixture-only assertion was corrected in the new review test before the final passing runs. No production/module code was changed by this reviewer.

## Reviewed safety chain

Cold-bound global Flush observation records exact final native ON/OFF masks under the outer native exclusion. Before forwarding kind0 KOFF, pending hardware KON for the affected physical voices is drained. Final exact consumption is observed through synchronized ENDX followed by pending KON/KOFF readback, with one shared4096-poll budget. Strict OFFserial>ONserial rejects a same-Flush KOFF-before-KON restart. Current physical epoch, inactive native state, disabled auto fields, no own pending native/hardware triggers, stable owner/VAB/serial/epoch snapshots,>=8 qualified CPU-max samples and synchronized ENVX0 prove quiescence without assuming PITCH0 or a particular attack/release envelope.

Historical physical-reader masks are retained across reassignment. Generic Close snapshots loaded allocation identity, and only MAIN at native busy1 may call the original VAB Close once. Loaded flag0 and fresh allocated-count decrement authenticate the expected normal native close outcome; failed/uncertain completion remains held and is not retried as a second free. Successful generic free increments and resets only that bank's generation/history. IRQ service does not enter the allocator.

## Concrete glue defect found and fixed

An earlier glue snapshot could resurrect an old RRD sidecar after Stop-only→quiet unpin, later generic free, and normal same-ID/address/header reuse: old rrd_diagnostics.vab_closed could remain0, so a new generation's foreign KeyOn poison matched the old ID/address/header and re-pinned stale state. The old restart helper likewise lacked native allocation-generation authority. Parent was notified immediately.

The reviewed final source now captures `rbg_status()->generation[bank]` at RRD bind and requires that exact native generation before old-sidecar resurrection or clearing native Stop flag4 for replay. Restart additionally checks loaded flag1 and exact allocation address/header. Old generic free/reload therefore invalidates the saved RRD authority even if visible ID/address/header values repeat.

The held RRD path intentionally keeps its stricter same-generation foreign uncertainty hold; generic normal prebind history is cleared only by the module's actual authenticated free. The final native-instruction/reuse companion matrix remains the parent's verification responsibility; this reviewer did not silently substitute host MMIO tests for it.
