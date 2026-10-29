from test_linked import *
P=Path(__file__).resolve().parent
NAMES=['srwf_psf_init','srwf_psf_all_key_off','srwf_psf_play','srwf_psf_volume','srwf_psf_stop','srwf_psf_close','srwf_psf_pause','srwf_psf_resume','srwf_native_tick_dispatch','srwf_native_alloc_observe']
TARGETS={'f_native_enter':'srwf_psf_enter_critical','f_native_leave':0x8010f69c,'f_native_keyon':0x800fea48,'f_native_all_key_off':0x800fc1c8,'f_native_play':0x800f9ea8,'f_native_volume':0x800fbe08,'f_native_stop':0x800fb898,'f_native_close':0x800f72b4,'f_native_pause':0x800f9e54,'f_native_resume':0x800fa064,'f_native_ramp':0x800fabe8}
def run(build):
 m=VM(build);rows=[]
 for name in NAMES:
  for align in(0,4):
   for value in(0,0xffffffff,7):
    def hook(q):
     assert q.r[29]%8==0 and q.r[4:8]==[3,1,2,0x76543210]
     for a in range(q.r[29],q.r[29]+16,4):q.put(a,0xeeeeeeee)
     q.r[28]=0x81234560;q.stub_return(value)
    m.hooks={m.sy[name+'_impl']:hook};assert m.call(name,(3,1,2,0x76543210),align)==signed(value)
    rows.append(dict(kind='ingress',entry=name,sp_mod8=align,value=value))
 for name,target in TARGETS.items():
  for value in(0,0xffffffff,7):
   def hook(q):
    assert q.r[28]==0x80145184 and q.r[29]%8==0 and q.r[4:8]==[2,3,4,60]
    if name=='f_native_keyon':assert [q.get(q.r[29]+16),q.get(q.r[29]+20)]==[111,17]
    for a in range(q.r[29],q.r[29]+16,4):q.put(a,0xeeeeeeee)
    q.r[28]=0xdeadbeef;q.stub_return(value)
   m.hooks={m.sy[target]if isinstance(target,str)else target:hook};assert m.call(name,(2,3,4,60,111,17),0)==signed(value)
   rows.append(dict(kind='egress',entry=name,value=value))
 report=dict(status='PASS_FINAL_LINKED_ABI',resident_sha256=m.meta['resident_sha256'],cases=rows,count=len(rows),limits=['Final linked veneers execute; destination functions are explicit ABI adversarial stubs','No native C lifecycle/hardware/audio claim'])
 (build/'final-abi.json').write_text(json.dumps(report,indent=2)+'\n')
 print('ABI PASS',len(rows))
if __name__=='__main__':run(Path(sys.argv[1])if len(sys.argv)>1 else P/'build-01')
