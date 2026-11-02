"""Resolve F's three internal skip/clock calls from an authenticated MIPS ELF."""
import hashlib
import struct
import subprocess

FUNCTIONS = {
    'F_BGM_DISPATCH': 'srwf_layer_tick_dispatch',
    'F_BGM_SET_BOUND': 'lpr_set_bound',
    'F_BGM_ENTER': 'f_native_enter',
    'F_BGM_LEAVE': 'f_native_leave',
    'F_BGM_DRAIN': 'srwf_main_tick_drain',
}


def call_gates(folder, build, core):
    elf = folder / 'resident.elf'
    if hashlib.sha256(elf.read_bytes()).hexdigest() != build['elf_sha256']:
        raise ValueError('resident ELF identity')
    if hashlib.sha256(core).hexdigest() != build['resident_sha256']:
        raise ValueError('resident image identity')
    functions = {}
    for line in subprocess.check_output(['nm', '-S', '--defined-only', str(elf)], text=True).splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[2] in ('t', 'T'):
            functions[fields[3]] = (int(fields[0], 16), int(fields[1], 16))

    def find(caller, callee, before=None):
        start, size = functions[caller]
        target = build['symbols'][callee]
        if start != build['symbols'][caller] or functions[callee][0] != target:
            raise ValueError('ELF/symbol mismatch')
        opcode = 0x0c000000 | ((target >> 2) & 0x03ffffff)
        matches = []
        for at in range(start, start + size, 4):
            off = at - 0x80200000
            if struct.unpack_from('<I', core, off)[0] != opcode:
                continue
            if before is not None and struct.unpack_from('<I', core, off - 4)[0] != before:
                continue
            matches.append((at, opcode))
        if len(matches) != 1:
            raise ValueError('expected one checked call: ' + caller + ' -> ' + callee)
        return matches[0]

    return [(*find('srwf_main_tick_drain', 'srwf_layer_tick_dispatch'), 'f_card_music_step'),
            (*find('srwf_main_tick_drain', 'srmt_take'), 'f_song_tick_take'),
            (*find('srwf_psf_play_impl', 'lpr_set_bound', 0x24040001), 'f_song_set_bound')]
