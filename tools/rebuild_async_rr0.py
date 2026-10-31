"""Remove synchronous SPU polling from the specialized record9 adapter.

The native writer remains unchanged. Submitted evidence is observed at the
next flush entry, with serial/ownership and original silence guards retained.
"""
import hashlib
SOURCE_SHA='a2e8fc7b1dee65e024202d01a3be175966aae242505c5aa7b34de519f3bb2621'
HEADER_SHA='d692fbd3e0a789eefd93f06a10a130065aa5d6e2aaf5c94ac8de9d7bab5a6c54'
def generate(data, header):
 if hashlib.sha256(data).hexdigest()!=SOURCE_SHA or hashlib.sha256(header).hexdigest()!=HEADER_SHA:raise ValueError('record9 source identity')
 s=data.decode();h=header.decode()
 def rep(a,b):
  nonlocal s
  if s.count(a)!=1:raise ValueError(a[:80])
  s=s.replace(a,b)
 h=h.replace('int irq_cookie;', 'int irq_cookie;\n uint32_t submitted_on,submitted_off,submitted_serial[24],submitted_flush[24];\n uint64_t submitted_off_epoch[24];')
 start=s.index('static int wait_consumed(');end=s.index('static int released_same_bank(',start);s=s[:start]+s[end:]
 pos=s.index('int rra_init(')
 observer='''/* Exclusion is held. One synchronized observation, no polling. */
static void observe_submitted(struct rra_adapter*a){
 unsigned v;uint32_t hw,on,off;struct rrn_stamp stamp;
 if(!(a->submitted_on|a->submitted_off)||!direct(a))return;
 (void)endx(a);hw=pending(a)|pending_off(a);
 on=masks(a->layer->native->masks.kon);off=masks(a->layer->native->masks.kof);
 stamp=a->io.stamp(a->io.context);if(stamp.source!=RRN_TIMER2_CPU_MAX)stamp.qualified=0;
 for(v=0;v<24;v++){
  struct rra_slot*t=&a->slots[v];uint32_t bit=1u<<v;
  if(a->submitted_on&bit){
   if(!t->tracked||t->serial!=a->submitted_serial[v]||!owned(a,v))a->submitted_on&=~bit;
   else if(!((hw|on|off)&bit)){
    if(rrn_post_flush(&t->gate,t->serial,t->gate.identity,1,a->submitted_flush[v],on,off,stamp)){t->gate.phase=RRN_FAILED;a->failed=1;count(&a->errors);}else count(&a->consumed);
    a->submitted_on&=~bit;
   }
  }
  if(a->submitted_off&bit){
   if(!t->force_pending||t->released.epoch!=a->submitted_off_epoch[v])a->submitted_off&=~bit;
   else if(!((hw|on|off)&bit)&&released_same_bank(a,v)){
    rrn_clock_begin(&t->release_clock,stamp);t->koff_consumed=1;a->submitted_off&=~bit;
   }
  }
 }
}
'''
 s=s[:pos]+observer+s[pos:]
 rep('a->irq_cookie=locked(a);a->active=1;', 'a->irq_cookie=locked(a);observe_submitted(a);a->active=1;')
 rep('unsigned v,budget=0;uint32_t target=0;struct snv_binding*n;struct rrn_stamp stamp;', 'unsigned v;uint32_t target=0;struct snv_binding*n;')
 rep('a->slots[v].gate.phase==RRN_QUEUED&&owned(a,v)', 'a->slots[v].gate.phase==RRN_QUEUED&&!(a->submitted_on&(1u<<v))&&owned(a,v)')
 start=s.index('  /* ENDX forces pending emulated samples;');end=s.index('\n /* Capture force KOFF',start)
 s=s[:start]+'''  for(v=0;v<24;v++)if(target&(1u<<v)){
   a->submitted_on|=1u<<v;a->submitted_serial[v]=a->slots[v].serial;
   a->submitted_flush[v]=a->flush_serial;
  }
 }
'''+s[end:]
 rep('if(wait_consumed(a,bit,bit,&budget)){stamp=a->io.stamp(a->io.context);if(stamp.source!=RRN_TIMER2_CPU_MAX)stamp.qualified=0;rrn_clock_begin(&s->release_clock,stamp);s->koff_consumed=1;}',
 'a->submitted_off|=bit;a->submitted_off_epoch[v]=s->released.epoch;')
 rep('struct snv_binding*n=a->layer->native;unsigned budget=0;int drained=0;', 'struct snv_binding*n=a->layer->native;')
 start=s.index('   /* Empty hardware KON before queueing KOFF');end=s.index('   sln_off(',start)
 s=s[:start]+'''   /* Post Stop once. Later consumed OFF + no pending ON/OFF + qualified
    * >=8 samples + unchanged release identity + ENVX0 prove quiescence. */
'''+s[end:]
 rep('if(!drained||!s->released.valid)a->unknown_force=1;', 'if(!s->released.valid)a->unknown_force=1;')
 if 'wait_consumed' in s or 'RRA_POLL_LIMIT' in s:raise ValueError('poll remains')
 return s,h
