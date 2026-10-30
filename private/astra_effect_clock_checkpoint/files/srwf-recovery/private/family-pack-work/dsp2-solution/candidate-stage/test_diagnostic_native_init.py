"""Execute exact saved diagnostic resident init in existing synthetic MIPS-I VM."""
if not __debug__:raise RuntimeError('Assertions required')
from pathlib import Path
import argparse,json,sys,hashlib,subprocess
D=Path(__file__).resolve().parent;ROOT=D.parents[4];P=ROOT/'srwf-recovery/private/native-entry-reconstruction';sys.path[:0]=[str(D),str(P)]
import prepare_diagnostic_media as m
from test_diagnostic_loader import read_iso
from test_linked import VM
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('matrix','dry'),required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve();need(D in out.parents and not out.exists(),'fresh private output');link=D/m.EXPECT[a.mode][0];elf=link/'candidate.elf';need(sha(elf.read_bytes())==m.EXPECT[a.mode][1],'ELF identity')
 media=D/('media-matrix-v2'if a.mode=='matrix'else'media-dry-v1');v=json.loads((media/'validation.json').read_text());raw=media/('SRWF_DSP2_'+a.mode+'_diagnostic.bin');need(sha(raw.read_bytes())==v['output_sha256'],'media identity')
 template,sy,sec=m.core_from_elf(elf);lay=v['layout'];core=read_iso(raw,lay['fcore_extent'][0],lay['fcore_directory_bytes']);packed=read_iso(raw,lay['bgm_extent'][0],640);off=sy['measured_index_table_reservation']-0x80200000;need(core==template[:off]+packed+template[off+640:],'bound resident mismatch')
 out.mkdir();(out/'FCORE.BIN').write_bytes(core);meta={'symbols':sy,'code_ranges':[[sec['.text'][3],sec['.text'][3]+sec['.text'][5]]],'resident_sha256':sha(core),'elf_sha256':sha(elf.read_bytes())};(out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')
 machine=VM(out);rc=machine.call('srwf_psf_init',limit=500_000_000);need(rc==1,'native init failed');report={'status':'PASS_SAVED_DIAGNOSTIC_NATIVE_INIT_SYNTHETIC_VM','mode':a.mode,'media_sha256':v['output_sha256'],'resident_sha256':sha(core),'calls':machine.calls,'load_hazards':len(machine.load_hazards),'limitations':['Synthetic MIPS-I VM, original executable inputs and real linked code; not emulator/hardware/audio','Init only; no physical clock, target voice or gameplay acceptance']};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],flush=True)
if __name__=='__main__':main()
