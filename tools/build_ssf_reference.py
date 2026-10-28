# Locally authored build driver for user-approved fixed ssfplay source only.
import pathlib,re,subprocess,shutil,json,hashlib,argparse,os,sys,struct
parser=argparse.ArgumentParser();parser.add_argument('--tool-root',type=pathlib.Path,default=pathlib.Path('srwf-work/private/toolchain/ssfplay-a28e0d7'));args=parser.parse_args();root=args.tool_root.resolve();verification=json.loads((root/'source-verification.json').read_text());assert verification['commit']=='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d' and verification['verified_git_blobs']==139;src=root/'niekvlessert-ssfplay_tools-a28e0d7';out=root/'build';gen=out/'generated';gen.mkdir(parents=True,exist_ok=True)
# Fail closed before compiling if approved source or platform has changed.
if sys.platform!='linux' or struct.calcsize('P')!=8 or struct.calcsize('l')!=8:
 raise RuntimeError('this audited configuration requires Linux LP64')
pinned=json.loads(pathlib.Path(__file__).with_name('ssf_reference_source_manifest.json').read_text())
for entry in pinned['blobs']:
 path=src/entry['path'];data=os.readlink(path).encode() if entry['mode']=='120000' else path.read_bytes()
 actual=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
 if actual!=entry['sha']:raise RuntimeError('approved source changed: '+entry['path'])
text=(src/'cmake/config.h.in').read_text();text=re.sub(r'#cmakedefine (\w+) 1',r'#define \1 1',text)
values=dict(PROJECT_VERSION='0.1.0',SIZEOF_CHAR=1,SIZEOF_SHORT=2,SIZEOF_INT=4,SIZEOF_LONG=8,SIZEOF_LONG_LONG=8,SIZEOF_OFF_T=8,SIZEOF_PTRDIFF_T=8,SIZEOF_SIZE_T=8,SIZEOF_VOID_P=8)
for k,v in values.items():text=text.replace('@'+k+'@',str(v))
if '@' in text:raise ValueError('unexpanded configuration')
(gen/'config.h').write_text(text);(gen/'trio').mkdir(exist_ok=True)
for n in ['trio.h','triodef.h','trionan.h','triop.h','triostr.h']:shutil.copyfile(src/'mednafen/src/trio'/n,gen/'trio'/n)
files=['src/ssfplay.cpp','src/mednafen_compat.cpp']+['mednafen/src/'+p for p in ['error.cpp','Stream.cpp','MemoryStream.cpp','FileStream.cpp','VirtualFS.cpp','PSFLoader.cpp','SSFLoader.cpp','compress/DecompressFilter.cpp','compress/ZLInflateFilter.cpp','string/string.cpp','hw_cpu/m68k/m68k.cpp','resampler/resample.c','trio/trio.c','trio/trionan.c','trio/triostr.c']]
flags=['-O2','-fsigned-char','-fwrapv','-fno-fast-math','-DHAVE_CONFIG_H=1','-DMDFN_DISABLE_PICPIE_ERRWARN=1','-DMDFN_DISABLE_NO_OPT_ERRWARN=1','-DSSFPLAY_STATIC=1','-I'+str(gen),'-I'+str(src/'include'),'-I'+str(src/'mednafen/include')];objects=[];commands=[]
for i,f in enumerate(files):
 obj=out/f'{i}.o';cpp=f.endswith('.cpp');cmd=['c++' if cpp else 'cc','-std=c++11' if cpp else '-std=gnu99']+flags+(['-O1'] if 'hw_cpu/m68k' in f else [])+['-c',str(src/f),'-o',str(obj)];commands.append(cmd);print('compile',f,flush=True);subprocess.run(cmd,check=True);objects.append(str(obj))
for tool in ['ssf2wav','ssf2vgm','scsp_dsp_trace']:
 ext='.c' if tool=='ssf2wav' else '.cpp';obj=out/(tool+'.o');cmd=['cc' if ext=='.c' else 'c++','-std=gnu99' if ext=='.c' else '-std=c++17']+flags+['-c',str(src/'tools'/(tool+ext)),'-o',str(obj)];commands.append(cmd);subprocess.run(cmd,check=True);cmd=['c++']+objects+[str(obj),'-lz','-lm','-o',str(out/tool)];commands.append(cmd);subprocess.run(cmd,check=True)
(root/'build-manifest.json').write_text(json.dumps(dict(commit='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d',commands=commands,binaries={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ['ssf2wav','ssf2vgm','scsp_dsp_trace']}),indent=2))
