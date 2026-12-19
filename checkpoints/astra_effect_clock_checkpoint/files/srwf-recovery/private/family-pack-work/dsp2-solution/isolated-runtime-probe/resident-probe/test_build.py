from pathlib import Path
import sys,subprocess
R=Path(__file__).resolve().parent;Q=R.parent;root=Q.parents[4];sys.path.insert(0,str(root/'srwf-recovery/private/astra-common-converter/common-current'));import suite
lock=suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
if (R/'generated/adapter_fixture.c').read_bytes()!=(suite.D/'test_layer_native.c').read_bytes():raise ValueError('fixture identity')
sources=[]
for p in suite.SOURCES:
 if p.name=='srwf_layer_native.c':p=root/'srwf-recovery/private/reconstruction-v5/src/srwf_layer_native.c'
 elif p.name in ('lfo_player.c','layer_profile_v2.c'):p=Q/p.name
 elif p.name in ('resident_bank.c','common_player_v2.c'):p=R/p.name
 sources.append(p)
flags=suite.FLAGS[:2]+['-I',str(R),'-I',str(Q),'-I',str(root/'srwf-recovery/private/reconstruction-v5/src')]+suite.FLAGS[2:]+['-Wno-unused-function']
subprocess.run(flags+[str(R/'test_resident_effect.c'),*map(str,sources),'-o',str(R/'test_resident_effect')],env=suite.ENV,check=True)
subprocess.run([str(R/'test_resident_effect'),str(suite.DRIVER)],env=suite.ENV,check=True)
suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
