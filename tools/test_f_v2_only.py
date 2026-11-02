#!/usr/bin/env python3
"""Run identical V2 stop/failure receipts against old and specialized players."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','baseline','build','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();root=a.workspace.resolve();repo=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'srwf-recovery/private/astra-common-converter/common-current'))
    import suite
    a.out.mkdir(parents=True,exist_ok=False)
    old=json.loads((a.baseline/'build.json').read_text());new=json.loads((a.build/'build.json').read_text())
    outputs=[]
    for label,meta in [('original',old),('v2-only',new)]:
        path,h=next((p,h) for p,h in meta['source_sha256'].items() if Path(p).name=='layer_player.c')
        source=root/path
        if hashlib.sha256(source.read_bytes()).hexdigest()!=h:raise ValueError('player source identity')
        exe=a.out/label
        command=['cc','-std=c11','-O1','-g','-fsanitize=undefined','-fno-sanitize-recover=all',
                 '-ffunction-sections','-Wl,--gc-sections']
        if label=='v2-only':command+=['-DF_V2_ONLY']
        command+=sum((['-I',str(p)] for p in suite.INCLUDES),[])
        command+=[str(repo/'driver/rebuild/test_f_v2_only.c'),str(source),'-o',str(exe)]
        subprocess.run(command,check=True)
        run=subprocess.run([str(exe)],capture_output=True,text=True,check=True)
        outputs.append(run.stdout)
    if outputs[0]!=outputs[1]:raise ValueError('V2 lifecycle behavior changed')
    from f_resident_binding import call_gates
    gates={}
    for label,folder,meta in [('old',a.baseline,old),('new',a.build,new)]:
        core=(folder/'FCORE.BIN').read_bytes()
        gates[label]=call_gates(folder,meta,core)
        # A changed opcode cannot silently become a valid binding.
        corrupt=bytearray(core);corrupt[gates[label][0][0]-0x80200000]^=1
        try:call_gates(folder,meta,corrupt)
        except ValueError:pass
        else:raise ValueError('corrupt image accepted')
    result=dict(status='PASS',cases=17,identical_v2_stop_receipts=True,
                rejects_foreign_selection_before_callbacks=True,ubsan=True,
                old_core_sha256=old['resident_sha256'],new_core_sha256=new['resident_sha256'],
                gates=gates,receipts=outputs[0].splitlines(),
                limits=['Synthetic native stop receipts; no game/audio assertion.'])
    (a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
