import sys,subprocess,os
from pathlib import Path
Q=Path(__file__).resolve().parent;root=Q.parents[4];P=root/'srwf-recovery/private/astra-common-converter/common-current';sys.path.insert(0,str(P));import suite
lock=suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
if (Q/'generated/test_layer_native.c').read_bytes()!=(suite.D/'test_layer_native.c').read_bytes():raise ValueError('adapter fixture changed')
incs=[Q]+suite.INCLUDES
sources=[Q/'test_player_effect.c']+[Q/s.name if s.name in ('lfo_player.c','layer_profile_v2.c') else s for s in suite.NATIVE]
flags=['cc','-std=c99','-O1','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fsanitize=address,undefined','-fno-omit-frame-pointer']+sum([['-I',str(p)]for p in incs],[])
subprocess.run(flags+list(map(str,sources))+['-o',str(Q/'test_player_effect')],check=True)
subprocess.run([str(Q/'test_player_effect'),str(suite.DRIVER)],env=suite.ENV,check=True)

suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
