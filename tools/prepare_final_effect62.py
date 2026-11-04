#!/usr/bin/env python3
"""Stage Final record62 with the same explicit bus4/EON policy used in F.
This approximates SS effects; it does not establish DSP or audio equivalence.
"""
import argparse,hashlib,json
from pathlib import Path
REPORT='fe6ce1b332690acce9514716df9c45ef5fa61ce2e398160bff684fc88c645b3f'
POLICY='live_bus4_binary_native_eon_diagnostic_v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(report,candidate):
    raw=report.read_bytes()
    if sha(raw)!=REPORT:raise ValueError('paired effect report')
    m=json.loads(raw);row=next(r for r in m['records'] if r['record']==62)
    folder=report.parent/'record-62';wet=(folder/'bus4-eon.vh').read_bytes();dry=(folder/'bus4-dry-control.vh').read_bytes()
    if [sha(wet),sha(dry)]!=row['vh_sha256'] or len(wet)!=len(dry):raise ValueError('effect VAB pair')
    differences=[i for i,(x,y) in enumerate(zip(wet,dry)) if x!=y]
    if not differences or differences!=row['changed_mode_offsets'] or any(wet[i]!=4 or dry[i]!=0 for i in differences):raise ValueError('only reviewed EON bytes may differ')
    vb=(candidate/'cache/record-62/samples.adpcm').read_bytes();detail=json.loads((folder/'bus4-eon.json').read_text())
    if sha(vb)!=row['input_sha256']['samples.adpcm'] or detail['policy']!=POLICY or detail['vh_sha256']!=sha(wet) or detail['vb_sha256']!=sha(vb) or detail['canonical_admission_changed'] is not False:raise ValueError('effect source/policy')
    return wet,vb

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('report','candidate','banks','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    wet,vb=verify(a.report,a.candidate);banks=json.loads(a.banks.read_text())
    if len(banks)!=61 or any(r['ps_archive']==73 or r['ss_record']==62 for r in banks):raise ValueError('61-entry baseline')
    a.out.mkdir();(a.out/'62.vh').write_bytes(wet);(a.out/'62.vb').write_bytes(vb)
    banks.append(dict(ps_archive=73,ss_record=62,evidence='Final menu No.41 and explicit existing F bus4/EON approximation',vh=str(a.out/'62.vh'),vb=str(a.out/'62.vb'),vh_sha256=sha(wet),vb_sha256=sha(vb),effect_policy=POLICY))
    (a.out/'banks.json').write_text(json.dumps(banks,indent=2)+'\n')
    (a.out/'report.json').write_text(json.dumps(dict(source_report_sha256=REPORT,policy=POLICY,record=62,ps_archive=73,vh_sha256=sha(wet),vb_sha256=sha(vb),canonical_admission_changed=False,audio_equivalence=False),indent=2)+'\n')
if __name__=='__main__':main()
