"""Local source-only SoundSelect extension planner. Does not alter original EXE.
Generated data source belongs in the private build, not a public asset repository.
"""
import hashlib, struct
from pathlib import Path
ORIGINAL_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
EXTRA_ARCHIVES = (33,44,55,56,57,67,68)
EXTRA_CUES = (37,48,66,67,68,61,78)
def offset(address): return address - 0x80010000 + 0x800
def inspect(exe):
    if hashlib.sha256(exe).hexdigest()!=ORIGINAL_SHA: raise ValueError('Exact original F executable required')
    table=exe[offset(0x8012ca74):offset(0x8012ca74)+108]
    if table[-2:]!=b'\xff\xff' or any(table[i]==255 for i in range(0,106,2)): raise ValueError('Original 53-entry table mismatch')
    mapper=exe[offset(0x80127164):offset(0x80127164)+80]
    if tuple(mapper[c] for c in EXTRA_CUES)!=EXTRA_ARCHIVES: raise ValueError('Cue/archive relation mismatch')
    extended=table[:106]+bytes(v for pair in zip(EXTRA_CUES,range(240,247)) for v in pair)+b'\xff\xff'
    return extended

def generate_c(exe):
    table=inspect(exe)
    labels=['{'+','.join(str(v) for v in f'{i:03}'.encode()+b'\xff')+'}' for i in EXTRA_ARCHIVES]
    return '''/* Generated private build data; original 53 entries preserved. */
const unsigned char srwf_soundselect_table[122] __attribute__((aligned(4))) = {'''+','.join(map(str,table))+'''};
static const unsigned char extra_labels[7][4] = {'''+','.join(labels)+'''};
const unsigned char *srwf_soundselect_label(const unsigned char *base, unsigned label) {
    if (label >= 240 && label < 247) return extra_labels[label-240];
    return ((const unsigned char *(*)(const unsigned char *, unsigned))0x8006805c)(base, label);
}
'''

def patch_plan(exe, table_address, hook_address):
    inspect(exe)
    if not (0x80200000 <= table_address < 0x805fff86 and table_address%4==0): raise ValueError('Table must be allocated in owned resident')
    if not (0x80200000 <= hook_address < 0x80600000 and hook_address%4==0): raise ValueError('Hook must be resident code')
    patches=[]
    # Both operands are checked against the original encoded instructions.
    for hi_at,lo_at,hi_old,lo_old,dest in [
        (0x800e387c,0x800e3884,0x3c038013,0x2463ca75,table_address+1),
        (0x800e3958,0x800e395c,0x3c038013,0x2471ca74,table_address),
        (0x800e3a5c,0x800e3a60,0x3c028013,0x2442ca74,table_address)]:
        for at,old,new in [(hi_at,hi_old,(hi_old&0xffff0000)|(((dest+0x8000)>>16)&65535)),(lo_at,lo_old,(lo_old&0xffff0000)|(dest&65535))]:
            if struct.unpack_from('<I',exe,offset(at))[0]!=old: raise ValueError('Patch preimage mismatch')
            patches.append((at,old,new))
    at=0x800e3894; old=0x0c01a017
    if struct.unpack_from('<I',exe,offset(at))[0]!=old: raise ValueError('Label call preimage mismatch')
    patches.append((at,old,0x0c000000|((hook_address>>2)&0x3ffffff)))
    return patches
