"""Generate a poll-free generic bank observer from authenticated F42 source.

Observes posted OFF batches at the NEXT native flush entry. Native writes stay
unchanged. Completion evidence retains the submitted epoch/flush serial, then
existing pending-mask, ownership, elapsed-sample and ENVX guards still apply.
No proof is granted for a post that still has hardware KON/KOFF pending.
"""
import hashlib

def retire_silent_release(s):
 """Finish a silent native tail only after the existing consumed-OFF proof.

 The callback queues an ADSR shadow update, not a free or ENVX reset. A later
 service must still observe actual SPU ENVX zero before closing the bank.
 """
 s='extern void srwf_retiring_release(unsigned, unsigned);\n'+s
 old='for(v=0;v<24;v++)if((e->mask&(1u<<v))&&r16(0x1f801c0cu+16*v))return;'
 new='''for(v=0;v<24;v++)if((e->mask&(1u<<v))&&r16(0x1f801c0cu+16*v)){
  /* Historical masks can include voices now belonging to another bank. */
  if(r16(RECORDS+54*v+24)==b && !r16(0x80150fc0u+16*v) && !r16(0x80150fc2u+16*v))
   srwf_retiring_release(b,v);
  return;
 }'''
 if s.count(old)!=1:raise ValueError('retiring release source shape')
 return s.replace(old,new)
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

def scope_custom(s):
 """Only banks actually used by generic custom playback need this guard."""
 needle='static struct rbg_entry rbg_banks[16];'
 assert s.count(needle)==1
 s=s.replace(needle,needle+'''
static uint32_t custom_banks;
void rbg_mark_custom(unsigned b){int c;if(!rbg_diagnostics.bound||b>=16)return;c=enter();custom_banks|=1u<<b;leave(c);}
''')
 # Move functions below enter/leave declarations.
 s=s.replace('void rbg_mark_custom(unsigned b){int c;if(!rbg_diagnostics.bound||b>=16)return;c=enter();custom_banks|=1u<<b;leave(c);}\n','')
 pos=s.index('static uint32_t pair(')
 s=s[:pos]+'''void rbg_mark_custom(unsigned b){int c;if(!rbg_diagnostics.bound||b>=16)return;c=enter();custom_banks|=1u<<b;leave(c);}
/* Caller has observed successful ORIGINAL native Close. No pending custom
 * allocation can be forgotten through this native-only completion path. */
void rbg_native_closed(unsigned b){int c;if(!rbg_diagnostics.bound||b>=16)return;c=enter();
 if(!rbg_banks[b].pending&&byte(0x801512a8u+b)==0){
  custom_banks&=~(1u<<b);rbg_diagnostics.historical_mask[b]=0;
  if(rbg_diagnostics.generation[b]!=UINT32_MAX){++rbg_diagnostics.generation[b];rbg_diagnostics.poison_mask&=~(1u<<b);}
 }
 leave(c);
}
'''+s[pos:]
 a='b=(unsigned)vab;c=enter();e=&rbg_banks[b];'
 assert s.count(a)==1
 s=s.replace(a,a+'if(!(custom_banks&(1u<<b))&&!e->pending){leave(c);return 0;}')
 a='e->pending=e->ready=e->baseline=0;rbg_diagnostics.pending_mask&=~(1u<<b);'
 assert s.count(a)==1
 s=s.replace(a,'custom_banks&=~(1u<<b);'+a)
 # Original native-only audio does not need custom SPU observation.
 a='if(!rbg_diagnostics.bound)return;\n if(rbg_flush_state.active)'
 assert s.count(a)==1
 s=s.replace(a,'if(!rbg_diagnostics.bound||(!custom_banks&&!rbg_diagnostics.pending_mask))return;\n if(rbg_flush_state.active)')
 s=s.replace('if(!rbg_diagnostics.bound)return;c=enter();for(b=0;b<16;b++)service(b);', 'if(!rbg_diagnostics.bound||!rbg_diagnostics.pending_mask)return;c=enter();for(b=0;b<16;b++)service(b);')
 s=s.replace('void rbg_main_service(void){unsigned b;int c;if(!rbg_diagnostics.bound)return;', 'void rbg_main_service(void){unsigned b;int c;if(!rbg_diagnostics.bound||!rbg_diagnostics.pending_mask)return;')
 return s
