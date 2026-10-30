"""Actual generated MIPS + original native dispatcher/registrar, synthetic time.

Device and BIOS/foreign-callback bodies are explicit fixtures. A tick is NEVER
derived from an instruction count. This is not an emulator/hardware result.
"""
from pathlib import Path
import json, sys
from build_scout import inputs, DEFAULT_BUILD
from scout_codegen import *
sys.path.insert(0,str(ROOT/'srwf-recovery/private/native-entry-reconstruction'))
from test_linked import VM, words

FOREIGN={0:0x80103244,2:0x80105574,3:0x80103358}

class ScoutFixture(VM):
    created=0
    def __init__(self):
        type(self).created+=1
        self.istat=0;self.imask=0;self.count=0;self.mode=0;self.flags=0
        self.target=0;self.irq_done=False;self.now=0;self.trace=[]
        self.read_events={};self.read_index=0;self.mark_events={}
        self.callback_order=[];self.foreign_costs={};self.native_calls=[]
        self.callback_snapshot=None;self.callback_preservations=0
        self.observe=False;self.reject_registration=False
        original,core,meta,blob,a,hooks,m=inputs()
        self.generated=a;self.scout_meta=m;self.base=m['base'];self.state=m['state']
        self.scout_symbols=a.labels;self.guard_hooks=hooks
        super().__init__(DEFAULT_BUILD)
        self.code.update(words(blob,self.base));self.ram[self.base-0x80000000:self.base-0x80000000+len(blob)]=blob
        self.sy.update(a.labels)
        baseline=json.loads((DEFAULT_BUILD/'media-preparation.json').read_text())['contract']['patches']
        for pc,pre,new in [*baseline,*m['patches']]:
            assert self.code[pc]==pre
            self.code[pc]=new;super().put(pc,new)
        self.put(INIT,1,2);self.put(0x8012d54c,1,1)
        for addr,val in PROVENANCE:self.put(addr,val)
        for i in range(11):self.put(TABLE+4*i,0)
        for i,p in FOREIGN.items():self.put(TABLE+4*i,p)
        self.imask=sum(1<<i for i in FOREIGN);self.put(SOFTMASK,self.imask,2)
        self.hooks={0x8010f72c:self.bios,0x8010f65c:self.bios,
                    0x80102e74:self.after_callback,0x800fa8b8:self.start_native}
        for i,p in FOREIGN.items():self.hooks[p]=lambda q,i=i:self.foreign_callback(i)
        self.observe=True

    def field(self,name):return super().get(self.state+O[name])
    def setfield(self,name,v):super().put(self.state+O[name],v)

    def get(self,addr,size=4):
        if TIMER<=addr<=TIMER+8:
            if self.observe:
                i=self.read_index;self.read_index+=1
                if i in self.read_events:self.read_events[i](self)
            if addr==TIMER:val=self.count
            elif addr==TIMER+8:val=self.target
            else:val=self.mode|self.flags|0x400;self.flags=0
            self.trace.append(('timer_read',self.now,addr,val,self.pc));return val
        if addr==ISTAT:return self.istat
        if addr==IMASK:return self.imask
        return super().get(addr,size)

    def put(self,addr,val,size=4):
        if addr==ISTAT:
            before=self.istat;self.istat&=val
            self.trace.append(('istat',self.now,before,val,self.istat,self.pc));return
        if addr==IMASK:
            self.trace.append(('imask',self.now,self.imask,val,self.pc));self.imask=val&65535;return
        if TIMER<=addr<=TIMER+8:
            assert addr in(TIMER,TIMER+4,TIMER+8)
            self.trace.append(('timer_write',self.now,addr,val,self.pc))
            if addr==TIMER:self.count=val&65535
            elif addr==TIMER+8:self.target=val&65535
            else:self.mode=val&1023;self.count=0;self.irq_done=False
            return
        if self.observe and self.base<=self.pc<self.state:
            allowed=(self.state<=addr<self.state+STATE_BYTES or
                     0x807fe000<=addr<0x80800000)
            assert allowed,('scout non-owned RAM write',hex(addr),hex(self.pc))
        assert not 0x1f801c00<=addr<0x1f802000,('SPU write',hex(addr))
        return super().put(addr,val,size)

    def advance(self,ticks):
        assert isinstance(ticks,int)and ticks>=0
        self.now+=ticks
        sync_enable=self.mode&1;sync_mode=(self.mode>>1)&3
        if sync_enable and sync_mode in(0,3):return
        old=self.count;end=old+ticks
        if end>=65536:self.flags|=0x1000
        hit=any(old<self.target+65536*k<=end for k in range(end//65536+1))
        if hit:
            self.flags|=0x800
            if self.mode&0x10 and(not self.irq_done or self.mode&0x40):
                self.istat|=64;self.irq_done=True
        self.count=end&65535

    def step(self):
        if self.pc in self.mark_events:self.mark_events.pop(self.pc)(self)
        if self.pc==self.scout_symbols['callback']:
            assert self.irq==0,'callback must remain IRQ-excluded'
            self.callback_order.append(6)
            self.callback_snapshot=(self.r[:],self.hi,self.lo)
        if self.pc==0x80102f68:
            self.native_calls.append(('registrar',self.irq,self.r[4],self.r[5]))
            if self.reject_registration:
                self.stub_return(0);return
        super().step()

    def bios(self,q):
        # Original registrar calls the native BIOS root-counter event wrapper;
        # its body is explicitly omitted. It runs only outside scout callback.
        assert self.callback_snapshot is None,'BIOS/native helper reached from scout IRQ callback'
        self.native_calls.append(('bios_stub',self.pc));self.stub_return(0)

    def start_native(self,q):
        self.native_calls.append(('native_audio_init_stub',self.pc))
        self.hi=0x12345678;self.lo=0x87654321;self.stub_return(0x1234)

    def foreign_callback(self,index):
        assert not self.istat&(1<<index),'native dispatcher must ACK before callback'
        self.callback_order.append(index);self.advance(self.foreign_costs.get(index,0));self.stub_return(0)

    def after_callback(self,q):
        if self.callback_snapshot:
            assert (self.r,self.hi,self.lo)==self.callback_snapshot,'full GPR/HI/LO callback preservation'
            self.callback_preservations+=1;self.callback_snapshot=None
        self.step()

    def acquire(self):
        self.irq=1;self.call('arm',align=0)
        return self.field('active')==1

    def callback_direct(self):
        self.irq=0;self.call('callback',align=0)
        # Direct call lacks dispatcher return marker; call() has already checked
        # ABI but compare its entry snapshot for full callback output preservation.
        assert (self.r,self.hi,self.lo)==self.callback_snapshot
        self.callback_snapshot=None

    def dispatch(self,pending=0):
        self.istat|=pending;self.irq=0;self.call(0x80102d98,align=0)

    def stop(self,enabled=True):
        self.irq=int(enabled);self.call('stop_main_or_irq',align=0)

    def hardware_events(self):
        return [r for r in self.trace if r[0]in('timer_write','istat','imask')]
