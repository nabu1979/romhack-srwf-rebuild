"""Generate a poll-free generic bank observer from authenticated F42 source.

Observes posted OFF batches at the NEXT native flush entry. Native writes stay
unchanged. Completion evidence retains the submitted epoch/flush serial, then
existing pending-mask, ownership, elapsed-sample and ENVX guards still apply.
No proof is granted for a post that still has hardware KON/KOFF pending.
"""
import hashlib
SOURCE_SHA='5e9ce0bdace3a1e8921a608e3ab9c7917d228a0acfeaf4a8767292089eef9bfc'
def generate(data):
 if hashlib.sha256(data).hexdigest()!=SOURCE_SHA:raise ValueError('bank source identity')
 s=data.decode()
 def replace(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError(a[:80])
  s=s.replace(a,b)
 replace('static struct {uint32_t depth,on,off,budget;int cookie;',
 '''static struct {uint32_t depth,on,off,budget;
 uint32_t submitted_off,submitted_serial[24];uint64_t submitted_epoch[24];
 int cookie;''')
 start=s.index('static int poll(');end=s.index('\nint rbg_bind(',start)
 s=s[:start]+'''/* One observation per flush, before new writes. Never busy-wait. */
static void observe_submitted(void){unsigned v;uint32_t pending,ready;
 if(!rbg_flush_state.submitted_off||!direct())return;
 sync_spu();pending=pair(0x1f801d88u)|pair(0x1f801d8cu);
 ready=rbg_flush_state.submitted_off&~pending;
 for(v=0;v<24;v++)if(ready&(1u<<v)){
  off_serial[v]=rbg_flush_state.submitted_serial[v];
  off_epoch[v]=rbg_flush_state.submitted_epoch[v];
 }
 rbg_flush_state.submitted_off&=~ready;
}
'''+s[end:]
 replace('rbg_flush_state.cookie=enter();rbg_flush_state.active=1;',
         'rbg_flush_state.cookie=enter();observe_submitted();rbg_flush_state.active=1;')
 replace('else{rbg_flush_state.off_seen=1;rbg_flush_state.off=mask;rbg_flush_state.predrained=(uint8_t)poll(mask,0);if(!rbg_flush_state.predrained)rbg_flush_state.bad=1;}',
         'else{rbg_flush_state.off_seen=1;rbg_flush_state.off=mask;}')
 start=s.index('void rbg_flush_leave(void)');end=s.index('\nstatic int identity(',start)
 s=s[:start]+'''void rbg_flush_leave(void){unsigned v;int c;
 if(!rbg_diagnostics.bound||!rbg_flush_state.active)return;
 if(rbg_flush_state.depth>1){--rbg_flush_state.depth;return;}
 if(!direct())bad_mode();
 for(v=0;v<24;v++)if(rbg_flush_state.on&(1u<<v))on_serial[v]=rbg_diagnostics.flush_serial;
 if(!rbg_flush_state.bad&&direct()&&rbg_flush_state.off_seen&&rbg_flush_state.on_seen){
  for(v=0;v<24;v++)if(rbg_flush_state.off&(1u<<v)){
   rbg_flush_state.submitted_off|=1u<<v;
   rbg_flush_state.submitted_serial[v]=rbg_diagnostics.flush_serial;
   rbg_flush_state.submitted_epoch[v]=rbg_epochs->slots[v].epoch;
  }
 }
 c=rbg_flush_state.cookie;rbg_flush_state.active=0;rbg_flush_state.depth=0;leave(c);
}
'''+s[end:]
 if 'while(' in s or 'poll(' in s:raise ValueError('poll loop remains')
 return s
