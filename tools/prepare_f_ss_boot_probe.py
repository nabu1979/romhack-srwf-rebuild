#!/usr/bin/env python3
"""Instrument a private, pinned Yabause checkout to locate SS startup audio.
This diagnostic emulator is never a PS acceptance test or a distributed binary.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path
REV='8926b0c6c347f8c5c755911ddb0ac695420ffbf8'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);a=p.parse_args();root=a.source.resolve()
 if 'private' not in root.parts or subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=REV:raise ValueError('private pinned checkout required')
 if subprocess.check_output(['git','status','--porcelain','--','yabause/src/scsp.c','yabause/src/libretro/libretro.c'],cwd=root):raise ValueError('pristine source files required')
 paths=[root/'yabause/src/scsp.c',root/'yabause/src/libretro/libretro.c'];before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
 p=paths[0];s=p.read_text();marker='void FASTCALL\nSh2SoundRamWriteByte';assert s.count(marker)==1
 helper='''extern unsigned srwf_probe_frame;
static void srwf_queue_probe(SH2_struct *sh, u32 addr, unsigned size) {
   unsigned a = addr & 0x7ffff;
   /* Optional bounded PCM writes. Values are numeric BE words, records LE on
      this x86_64 host. This capture window belongs to the recorded cold boot. */
   const char *path = getenv("SRWF_PCM_LOG");
   if (path && a >= 0x7c000 && srwf_probe_frame >= 1260 && srwf_probe_frame <= 1685) {
      static FILE *f;
      if (!f) f=fopen(path, "wb");
      if (f) { uint32_t v[4]={srwf_probe_frame-1,a,size,0}; for(unsigned i=0;i<size;i++) v[3]=(v[3]<<8)|T2ReadByte(SoundRam,a+i); fwrite(v,16,1,f); }
   }
   if (a < 0x700 || a >= 0x780 || (a & 15) >= 2) return;
   unsigned base = a & ~15;
   if (!T2ReadWord(SoundRam, base)) return;
   fprintf(stderr, "SRWF_CMD frame=%u addr=%x size=%u bytes=", srwf_probe_frame - 1, a, size);
   for (unsigned i = 0; i < 16; i++) fprintf(stderr, "%02x", T2ReadByte(SoundRam, base+i));
   fprintf(stderr, " pc=%x pr=%x sp=%x r4=%x r5=%x\\n", sh->regs.PC, sh->regs.PR, sh->regs.R[15], sh->regs.R[4], sh->regs.R[5]);
}

'''
 s=s.replace(marker,helper+marker)
 for typ,size in [('Byte',1),('Word',2),('Long',4)]:
  old=f'   SoundRamWrite{typ}(addr, val);\n}}';assert s.count(old)==1;s=s.replace(old,f'   SoundRamWrite{typ}(addr, val);\n   srwf_queue_probe(sh, addr, {size});\n}}')
 p.write_text(s)
 p=paths[1];s=p.read_text();old='void retro_run(void)\n{';assert s.count(old)==1;s=s.replace(old,'unsigned srwf_probe_frame = 0;\n'+old+'\n   srwf_probe_frame++;')
 s=s.replace('struct retro_memory_descriptor descs[2]', 'extern u8 *SoundRam;\n   struct retro_memory_descriptor descs[3]')
 s=s.replace('{ RETRO_MEMDESC_SYSTEM_RAM, HighWram', '{ RETRO_MEMDESC_SYSTEM_RAM, SoundRam, 0, 0x5a00000, 0, 0, 0x80000, "SoundRam" },\n      { RETRO_MEMDESC_SYSTEM_RAM, HighWram');p.write_text(s)
 print(json.dumps(dict(upstream=REV,before_sha256=before,after_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})))

if __name__=='__main__':main()
