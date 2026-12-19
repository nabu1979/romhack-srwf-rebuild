"""Unconnected host leaf versus authenticated original F Flush instructions.

Synthetic engine RAM and SPU bank only. No timer/IRQ/game/device connection.
"""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import sys

P = Path(__file__).resolve().parent
ROOT = P.parents[3]
sys.path.insert(0, str(ROOT / 'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE = ROOT / 'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'

ADDR = dict(records=0x80150a90, shadow=0x80150fc0, dirty=0x80150fa0,
            kon=0x80150a80, kof=0x80151188)
SIZES = dict(records=1296, shadow=384, dirty=24, kon=4, kof=4, spu=384)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--library', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise ValueError('fresh report required')
    lib = ctypes.CDLL(str(a.library.resolve()))
    arrays = {n: (ctypes.c_uint8 * size).in_dll(lib, n) for n, size in SIZES.items()}
    gate = (ctypes.c_uint8 * lib.gate_bytes()).in_dll(lib, 'gate')
    for name in ('setup', 'apply', 'old_apply', 'apply_invalid_mmio'):
        getattr(lib, name).argtypes = [ctypes.c_uint]
    def put(n, off, value, size=2):
        for i in range(size): arrays[n][off + i] = (value >> (8 * i)) & 255
    def state():
        return {n: bytes(v) for n, v in arrays.items()}
    def snapshot():
        return state(), bytes(gate)
    def machine(st):
        m = native_flush.Native()
        for n, address in ADDR.items():
            offset = address & 0x1fffffff
            m.mem[offset:offset + len(st[n])] = st[n]
        # Explicit synthetic positive ENVX. The instruction model does not
        # advance audio, so this fixture prevents an invented silence witness.
        for v in range(24): m.mmio[(0x1f801c0c + 16 * v, 2)] = 0x6000
        return m
    def field_writes(io, v):
        base = 0x1f801c00 + 16 * v
        return [w for w in io if base <= w[0] < base + 16]
    def live_fixture(v, mask):
        assert lib.setup(v) == 0
        foreign = (v + 7) % 24
        for voice in (v, foreign):
            for j in range(8): put('shadow', voice * 16 + j * 2, 0x100 + j + voice)
        put('dirty', v, mask, 1)
        put('dirty', foreign, 0x3d, 1)
        put('kon', 0, 1 << foreign, 4)
        put('kof', 0, 1 << foreign, 4)
        assert lib.publish() == 0
        return foreign
    def expected_after(before, v, pitch, tail):
        expected = {n: bytearray(b) for n, b in before.items()}
        encoded = pitch.to_bytes(2, 'little')
        expected['shadow'][16*v+4:16*v+6] = encoded
        expected['spu'][16*v+4:16*v+6] = encoded
        if not tail: expected['records'][54*v+4:54*v+6] = encoded
        expected['dirty'][v] &= ~4
        return {n: bytes(b) for n, b in expected.items()}

    live_cases = tail_cases = original_flush_runs = 0
    for tail in (False, True):
        for v in range(24):
            for mask in range(256):
                if mask & ~0x3d: continue
                foreign = live_fixture(v, mask)
                if tail:
                    assert lib.stop_capture() == 0
                    assert lib.publish_tail() == 0
                    snap = snapshot()
                    assert lib.old_apply(1111) == 1 and snapshot() == snap
                before = state()
                pitch = 0x1234 + v
                assert lib.apply(pitch) == 0
                after = state()
                assert after == expected_after(before, v, pitch, tail), (tail, v, mask)
                # Reference: queue precisely the desired pitch through normal
                # Flush. Compare that with our early single pitch store followed
                # by the unchanged original Flush, preserving all other work.
                queued = {n: bytearray(b) for n, b in before.items()}
                queued['shadow'][16*v+4:16*v+6] = pitch.to_bytes(2, 'little')
                queued['dirty'][v] |= 4
                if not tail: queued['records'][54*v+4:54*v+6] = pitch.to_bytes(2, 'little')
                reference, following = machine(queued), machine(after)
                reference.run(); following.run(); original_flush_runs += 2
                pitch_write = (0x1f801c04 + 16*v, 2, pitch)
                assert [w for w in reference.io if w[0] == pitch_write[0]] == [pitch_write]
                assert all(w[0] != pitch_write[0] for w in following.io)
                assert [w for w in reference.io if w[0] != pitch_write[0]] == following.io
                # Hardware final state and foreign stream are identical;
                # only our intended pitch store moves earlier in time.
                following.mmio[(pitch_write[0], 2)] = pitch
                assert following.mmio == reference.mmio
                assert field_writes(following.io, foreign) == field_writes(reference.io, foreign)
                for n, address in ADDR.items():
                    off = address & 0x1fffffff
                    assert following.mem[off:off+SIZES[n]] == reference.mem[off:off+SIZES[n]]
                # A second ordinary Flush has no newly introduced voice field
                # or own KON/KOFF. Existing global EON/NON writes are native.
                following.run(); original_flush_runs += 1
                assert not field_writes(following.io, v)
                ownbit = 1 << (v & 15)
                trigger_addresses = (0x1f801d88 + (2 if v >= 16 else 0),
                                     0x1f801d8c + (2 if v >= 16 else 0))
                assert all(not val & ownbit for adr, _, val in following.io if adr in trigger_addresses)
                if tail: tail_cases += 1
                else: live_cases += 1

    rejected_dirty = 0
    for v in range(24):
        for mask in range(256):
            if not mask & ~0x3d: continue
            live_fixture(v, mask)
            snap = snapshot()
            assert lib.apply(1111) == -1 and snapshot() == snap
            rejected_dirty += 1

    stale_modes = ('steal', 'cancel', 'new_session', 'mutate_backing', 'reassign_same_tuple', 'disable')
    rejection_modes = stale_modes + ('owner', 'auto30', 'auto42', 'pending_on', 'pending_off', 'dead_state')
    live_rejections = []
    for v in range(24):
        for mode in rejection_modes:
            live_fixture(v, 0x3d)
            if mode in stale_modes: getattr(lib, mode)()
            elif mode == 'owner': put('records', 54*v+16, 0x21)
            elif mode.startswith('auto'): put('records', 54*v+int(mode[4:]), 1)
            elif mode == 'pending_on': put('kon', 0, 1 << v, 4)
            elif mode == 'pending_off': put('kof', 0, 1 << v, 4)
            elif mode == 'dead_state': put('records', 54*v+29, 0, 1)
            snap = snapshot()
            assert lib.apply(1111) == 1 and snapshot() == snap, (v, mode)
            # Even an unusable synthetic MMIO pointer is never dereferenced on
            # a stale path. This is process memory, not actual device access.
            assert lib.apply_invalid_mmio(1111) == 1 and snapshot() == snap
            live_rejections.append((v, mode))

    tail_rejections = []
    for v in range(24):
        for mode in ('steal', 'new_session', 'disable', 'mutate_backing', 'record_age', 'pending_on'):
            live_fixture(v, 5)
            assert lib.stop_capture() == 0 and lib.publish_tail() == 0
            if mode in stale_modes: getattr(lib, mode)()
            elif mode == 'record_age': put('records', 54*v+12, 1)
            else: put('kon', 0, 1 << v, 4)
            snap = snapshot()
            assert lib.apply(1111) == 1 and snapshot() == snap, (v, mode)
            tail_rejections.append((v, mode))

    invalid_cases = 0
    for v in range(24):
        for pitch in (0, 0x4000, 0xffff):
            live_fixture(v, 5); snap = snapshot()
            assert lib.apply(pitch) == -1 and snapshot() == snap
            invalid_cases += 1
        live_fixture(v, 5)
        assert lib.publish() == -1  # one active publication, no overwrite
        lib.poison_serial(); lib.disable(); snap = snapshot()
        assert lib.publish() == -1 and lib.apply(1111) == 1 and snapshot() == snap
        invalid_cases += 2

    # post-normal-Flush contract cannot be faked by merely publishing while an
    # own trigger is pending. It remains caller-proven even when masks are zero.
    for kind in ('kon', 'kof'):
        for v in range(24):
            assert lib.setup(v) == 0
            put(kind, 0, 1 << v, 4); snap = snapshot()
            assert lib.publish() == -1 and snapshot() == snap
            invalid_cases += 1

    report = dict(status='PASS_UNCONNECTED_PITCH_LEAF_AND_ORIGINAL_FLUSH_COMPOSITION',
                  live_dirty_cases=live_cases, tail_dirty_cases=tail_cases,
                  unsupported_dirty_rejections=rejected_dirty,
                  live_stale_conflict_rejections=len(live_rejections),
                  tail_stale_conflict_rejections=len(tail_rejections),
                  invalid_or_publication_rejections=invalid_cases,
                  original_flush_instruction_runs=original_flush_runs,
                  all_24_voices=True, exact_native_ram_write_allowlist=True,
                  exact_one_pitch_halfword_write_on_success=True,
                  masks_foreign_state_and_nonpitch_pending_preserved=True,
                  next_flush_no_pitch_replay=True, second_flush_no_trigger_replay=True,
                  original_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),
                  limits=['Synthetic RAM/SPU and positive ENVX fixture, not emulator audio.',
                          'No IRQ, timer, producer binding or media change.',
                          'Caller must prove shared native exclusion and post-Flush onset provenance.',
                          'No cycle/edge-latency or hardware-register acceptance yet.',
                          'Native context must outlive the gate and be invalidated before reset/reuse.'])
    a.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
