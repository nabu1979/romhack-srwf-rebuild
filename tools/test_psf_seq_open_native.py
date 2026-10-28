#!/usr/bin/env python3
"""Actual PSF SsSeqOpen instructions in a bounded self-authored host model.

Not hardware/emulator execution. Private source/state inputs are never changed.
The base machine models load/branch delay slots. Only signed/unsigned DIV is
added here; unimplemented instructions and divide-by-zero fail closed.
"""
import hashlib
import struct
import unittest
from pathlib import Path
from test_psf_resident_loader import Machine, signed

ROOT = Path(__file__).resolve().parent.parent
EXE_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
ENTRY = 0x800f7918
RETURN = 0xdead0000


class SeqMachine(Machine):
    def __init__(self, code, registers, ram):
        super().__init__(code, ENTRY, registers)
        self.ram = ram

    def get(self, address, size=4):
        if address % size:
            raise ValueError('unaligned access')
        result = 0
        for i in range(size):
            a = (address + i) & 0xffffffff
            if a in self.memory:
                value = self.memory[a]
            elif 0x80000000 <= a < 0x80000000 + len(self.ram):
                value = self.ram[a - 0x80000000]
            else:
                raise ValueError(f'unmapped read {a:08x}')
            result |= value << (8 * i)
        return result

    def step(self):
        word = self.code[self.pc]
        fn = word & 63
        if word >> 26 == 0 and fn in (26, 27):
            rs, rt = (word >> 21) & 31, (word >> 16) & 31
            # DIV operands must be read before a pending load commits.
            x, y = self.r[rs], self.r[rt]
            if self.pending_load and self.pending_load[0] in (rs, rt):
                self.load_hazards.append((self.pc, self.pending_load[0]))
            if fn == 26:
                x, y = signed(x), signed(y)
            if y == 0:
                raise ValueError('division by zero is outside this model contract')
            quotient = abs(x) // abs(y) * (1 if x * y >= 0 else -1)
            self.lo = quotient & 0xffffffff
            self.hi = (x - quotient * y) & 0xffffffff
            # Reuse the base machine's pending-load and branch pipeline advance.
            pc = self.pc
            self.code[pc] = 0
            try:
                super().step()
            finally:
                self.code[pc] = word
        else:
            super().step()


class NativeSeqOpenModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = (ROOT / 'private/inputs/ps-f/files/SLPS_017.27').read_bytes()
        assert hashlib.sha256(exe).hexdigest() == EXE_SHA
        cls.code = {0x80010000 + i - 2048: struct.unpack_from('<I', exe, i)[0]
                    for i in range(2048, len(exe) - 3, 4)}
        cls.ram = (ROOT / 'private/silent_v002/ram.bin').read_bytes()
        assert len(cls.ram) == 8 * 1024 * 1024
        # This real observed state has five initialized, closed sequence contexts.
        assert struct.unpack_from('<II', cls.ram, 0x1501f0) == (0xffffffe0, 60)
        cls.ctx = struct.unpack_from('<I', cls.ram, 0x1501f8)[0]
        assert cls.ctx == 0x80145df0
        assert struct.unpack_from('<I', cls.ram, (cls.ctx & 0x7fffff) + 0x98)[0] == 0
        archive = (ROOT / 'private/title_trial_v002/extracted/BGM.BIN').read_bytes()
        table_offset = 45 * 8
        start = table_offset + struct.unpack_from('<I', archive, table_offset)[0]
        end = table_offset + 4 + struct.unpack_from('<I', archive, table_offset + 4)[0]
        vh = start + struct.unpack_from('<I', archive, start)[0]
        assert start + 8 < vh < end <= len(archive)
        cls.seq = archive[start + 8:vh]
        assert len(cls.seq) == 28
        # Semantic header constraints, no copied game asset fixture in this file.
        assert int.from_bytes(cls.seq[4:8], 'big') == 1
        assert int.from_bytes(cls.seq[8:10], 'big') == 96
        assert int.from_bytes(cls.seq[10:13], 'big') == 500000

    def run_open(self, seq):
        regs = [0] * 32
        regs[4], regs[5], regs[29], regs[31] = 0x801a0008, 1, 0x801ff000, RETURN
        machine = SeqMachine(self.code, regs, self.ram)
        for i, byte in enumerate(seq):
            machine.put(0x801a0008 + i, byte, 1)
        for _ in range(10000):
            if machine.pc == RETURN:
                return machine
            # Invalid-version branch only prints a diagnostic. Stub that libc
            # call explicitly; all validation and return instructions still run.
            if machine.pc == 0x8010ec5c:
                self.assertEqual(seq[7], 2)
                self.assertIsNone(machine.pending_load)
                machine.pc = machine.r[31]
                machine.next_pc = machine.pc + 4
                machine.r[2] = 0
            else:
                machine.step()
        self.fail('bounded instruction limit exceeded')

    def test_actual_trial_dummy_opens_and_satisfies_context_guard(self):
        m = self.run_open(self.seq)
        self.assertEqual(signed(m.r[2]), 0)
        self.assertEqual(m.get(0x801501f0), 0xffffffe1)
        self.assertEqual(m.get(self.ctx + 0x26, 1), 1)
        self.assertEqual(m.get(self.ctx + 0x98), 0)
        self.assertEqual(m.get(self.ctx + 0x50, 2), 96)
        self.assertEqual(m.get(self.ctx + 0x8c), 120)
        self.assertEqual(m.get(self.ctx + 0x84), 0)
        self.assertEqual(m.get(self.ctx), 0x801a0018)
        self.assertEqual(m.get(m.get(self.ctx), 1), 255)
        self.assertEqual(len(m.executed), 480)

    def test_invalid_version_returns_minus_one_not_valid_owner(self):
        seq = bytearray(self.seq)
        seq[7] = 2
        m = self.run_open(seq)
        self.assertEqual(signed(m.r[2]), -1)
        # Original library sets the allocation bit before validation, and does
        # not roll it back on this failure. Do not assert a fictitious cleanup.
        self.assertEqual(m.get(0x801501f0), 0xffffffe1)
        self.assertIn(0x800f9b38, m.executed)
        self.assertNotIn(0x800f9b60, m.executed)


if __name__ == '__main__':
    unittest.main()
