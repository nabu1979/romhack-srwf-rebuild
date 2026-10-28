#!/usr/bin/env python3
"""Static guarded call/byte audit for a proposed native voice transaction.
Does not patch, activate a hook, or emit original executable bytes into Git.
"""
import pathlib,struct,json,hashlib
p=pathlib.Path('srwf-work/private/inputs/ps-f/files/SLPS_017.27');b=p.read_bytes();sha=hashlib.sha256(b).hexdigest();assert sha=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
def offset(a):return a-0x80010000+0x800
def calls(addr):
 ins=0x0c000000|(addr>>2&0x3ffffff)
 return [hex(0x80010000+i-0x800) for i in range(0x800,len(b)-3,4) if struct.unpack_from('<I',b,i)[0]==ins]
ranges={'bios_enter_critical':(0x8010f68c,0x8010f69c),'bios_exit_critical':(0x8010f69c,0x8010f6ac),'allocator_exit':(0x800ff4c0,0x800ff4c8),'tick_tail_before_unlock':(0x800fabb0,0x800fabb8),'vm_init_entry':(0x800fe658,0x800fe668),'normal_exact_release':(0x800ffe68,0x800fff34),'flush_pending':(0x800fe070,0x800fe120),'keyon_allocator_call':(0x800fec98,0x800fecc4)}
report=dict(status='STATIC_CONTRACT_NOT_ACTIVE_HOOK',executable_sha256=sha,regions={k:dict(ram_start=hex(lo),ram_end=hex(hi),raw_offset=offset(lo),sha256=hashlib.sha256(b[offset(lo):offset(hi)]).hexdigest())for k,(lo,hi)in ranges.items()},direct_jal_sites={hex(a):calls(a) for a in [0x800fea48,0x800ff238,0x800ffe68,0x800fe478,0x800fdcc8,0x800fe658,0x8010f68c,0x8010f69c,0x800ff10c,0x800f9838]})
pathlib.Path('srwf-work/private/psf_voice_transaction_audit.json').write_text(json.dumps(report,indent=2)+'\n')
# Validate bounded single-tone invariant against actual staging bytes, not writer
# intent. Native selector uses inclusive tone bytes6/7 and tone sample byte22.
root=pathlib.Path('srwf-work/private');vh=(root/'vab_staging/trial.vh').read_bytes()
mapping=json.loads((root/'vab_staging/report.json').read_text())['program_map']
pairs={(x['source_program'],x['channel']):x['vab_program'] for x in mapping}
notes=json.loads((root/'converted_mio_trial/events.json').read_text())['notes'];counts={};bad=[]
for n in notes:
    program=pairs[n['program'],n['channel']];tone_count=vh[32+program*16]
    assert tone_count<=16
    tones=[vh[2080+(program*16+i)*32:2080+(program*16+i+1)*32] for i in range(tone_count)]
    matches=[t for t in tones if t[6]<=n['key']<=t[7]];counts[len(matches)]=counts.get(len(matches),0)+1
    if len(matches)!=1 or not 1<=struct.unpack_from('<H',matches[0],22)[0]<=21:bad.append(n['event_order'])
assert not bad and counts=={1:len(notes)}
(root/'vab_staging/single_voice_audit.json').write_text(json.dumps(dict(note_match_counts=counts,invalid_or_noise_matches=bad,vh_sha256=hashlib.sha256(vh).hexdigest()),indent=2)+'\n')
