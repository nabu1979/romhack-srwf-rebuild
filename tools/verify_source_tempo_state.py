"""Private-input bounded normal-mode tempo diagnostic; no media/audio output.

Explicit synthetic snapshot: segment0, residual=duration0<<8. This is not an
observation of startup phase or a complete song/loop duration simulation.
"""
import hashlib
import json
import struct
from pathlib import Path
from source_tempo_state import Segment, TempoState, U32

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
DRIVER_SHA = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
CALLS = 10000


def verify(raw, driver, calls=CALLS):
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('source revision')
    if hashlib.sha256(driver).hexdigest() != DRIVER_SHA:
        raise ValueError('driver revision')
    if type(calls) is not int or not 1 <= calls <= 100000:
        raise ValueError('bounded call budget')
    rows = []
    for record in range(65):
        tone, start, end, _ = struct.unpack_from('>4I', raw, record*16)
        if not 0 <= tone < start < end <= len(raw):
            raise ValueError('record bounds')
        count, pointer = struct.unpack_from('>HI', raw, start)
        base = start + pointer
        if count != 1 or not start+6 <= base <= end-8:
            raise ValueError('sequence directory')
        ppqn, ntempo, normal, loop = struct.unpack_from('>4H', raw, base)
        if not ntempo or normal != 8+8*ntempo or base+normal >= end:
            raise ValueError('tempo table extent')
        if not 8 <= loop < normal or (loop-8) % 8:
            raise ValueError('explicit aligned tempo loop required')
        segments = [Segment(*r) for r in struct.iter_unpack('>II', raw[base+8:base+normal])]
        loop_index = (loop-8)//8
        def state(current, residual):
            return TempoState(segments, ppqn=ppqn, loop_index=loop_index,
                              current_index=current, remaining_q8=residual)
        s = state(0, segments[0].duration_ticks << 8)
        ref_index, ref_residual = 0, s.remaining_q8
        transitions = wraps = 0
        visited = {0}
        peak_residual = ref_residual
        for _ in range(calls):
            old_index = ref_index
            dec = 512000 // (segments[ref_index].tempo // ppqn)
            change = ref_residual < dec
            if change:
                ref_index = loop_index if ref_index+1 == len(segments) else ref_index+1
                ref_residual = segments[ref_index].duration_ticks << 8
            else:
                ref_residual -= dec
            expected = dict(transition=change, segment=ref_index, decrement_q8=dec,
                            note_path_increment_q8=512000//(segments[ref_index].tempo//ppqn),
                            remaining_q8=ref_residual)
            if s.step() != expected or not 0 <= s.remaining_q8 <= U32:
                raise ValueError('state transition/reference mismatch')
            transitions += change
            wraps += bool(change and old_index == len(segments)-1)
            visited.add(ref_index)
            peak_residual = max(peak_residual, ref_residual)
        # The call budget may not reach every boundary. Separate explicit
        # boundary snapshots cover all edges, without claiming elapsed play.
        for index in range(len(segments)):
            edge = state(index, 0)
            result = edge.step()
            target = loop_index if index+1 == len(segments) else index+1
            if not result['transition'] or edge.current_index != target or edge.remaining_q8 != segments[target].duration_ticks << 8:
                raise ValueError('explicit boundary snapshot')
        rows.append(dict(record=record, tempo_segments=ntempo, loop_index=loop_index,
                         zero_duration_segments=sum(s.duration_ticks == 0 for s in segments),
                         eligible_calls=calls, observed_transitions=transitions,
                         observed_table_wraps=wraps, visited_segments=len(visited),
                         boundary_snapshots_checked=ntempo,
                         maximum_observed_residual_q8=peak_residual,
                         reference_match=True, overflow=False))
    return dict(scope='bounded host normal-mode independent-tempo state diagnostic; not startup measurement or runtime/audio acceptance',
                source_sha256=SOURCE_SHA, driver_sha256=DRIVER_SHA,
                initial_snapshot='current_index=0; remaining_q8=first duration<<8; explicitly synthetic',
                note_loop_policy='no note-loop reset or note scheduling in this isolated state',
                limits=['A bounded call budget does not imply a complete traversal; observed wraps are reported separately.',
                        'Per-segment boundary snapshots are independent probes, not continuous playback.',
                        'No startup phase, tempo override, pause/stop, voice or wall-clock model.'],
                summary=dict(records=len(rows), eligible_calls=sum(r['eligible_calls'] for r in rows),
                             observed_transitions=sum(r['observed_transitions'] for r in rows),
                             observed_table_wraps=sum(r['observed_table_wraps'] for r in rows),
                             records_without_observed_wrap=sum(r['observed_table_wraps']==0 for r in rows),
                             zero_duration_segments=sum(r['zero_duration_segments'] for r in rows),
                             boundary_snapshots_checked=sum(r['boundary_snapshots_checked'] for r in rows),
                             all_headers_and_ranges_valid=True, all_reference_matches=True, overflows=0),
                records=rows)


def main():
    folder = ROOT/'private/inputs/ss-f/files'
    report = verify((folder/'BGM.BIN').read_bytes(), (folder/'SDDRVS.TSK').read_bytes())
    (ROOT/'manifests/source-tempo-state.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report['summary'], indent=2))

if __name__ == '__main__':
    main()
