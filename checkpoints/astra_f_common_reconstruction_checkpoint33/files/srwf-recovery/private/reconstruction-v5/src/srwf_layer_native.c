#include "srwf_layer_native.h"
void sln_init(struct sln_adapter *a){unsigned i;volatile uint8_t*p=(volatile uint8_t*)a;if(a)for(i=0;i<sizeof(*a);i++)p[i]=0;}
static void retire(struct sln_adapter*a,uint32_t id){
 if(a->calculated&&a->calculated->retire(a->values.context,id)){a->fault=1;a->unresolved=1;}
}
static void reap(struct sln_adapter*a){
 unsigned i,j;int locked=a->native->api.enter(a->native->api.opaque);
 for(i=0;i<24;i++)if(a->notes[i].live){
  for(j=0;j<24;j++)if(a->native->valid[j]&&a->native->notes[j].note==a->notes[i].id&&
    svl_owned(a->native->epochs,a->native->notes[j])&&svs_owned(a->native->shadow,a->native->session,j,a->notes[i].id))break;
  if(j==24){retire(a,a->notes[i].id);a->notes[i].live=0;a->stolen++;}
 }
 for(i=0;i<24;i++)if(a->tails[i].token.valid&&!srt_owned_locked(a->native->epochs,a->native->shadow,a->native->masks,&a->tails[i].token)){retire(a,a->tails[i].token.note);a->tails[i].token.valid=0;}
 if(locked==1)a->native->api.exit(a->native->api.opaque);
}
static int calculate(struct sln_adapter*a,const struct sfl_event*e,uint32_t id,unsigned wheel,struct svs_values*v){
 if(a->calculated)return a->calculated->current(a->values.context,e,id,wheel,v);
 return a->state_values?a->state_values(a->values.context,e,id,wheel,a->phase,v):a->values.note(a->values.context,e,v);
}
int sln_state_values(struct sln_adapter*a,sln_state_fn fn){unsigned i;if(!a||a->calculated)return -1;for(i=0;i<24;i++)if(a->notes[i].live||a->tails[i].token.valid)return -1;a->state_values=fn;return 0;}
int sln_calculated_values(struct sln_adapter*a,const struct sln_calculated_values*v){
 unsigned i;if(!a||!a->bound||a->fault||a->unresolved||!v||!v->preflight||!v->allocated||!v->current||!v->retire)return -1;
 for(i=0;i<24;i++)if(a->notes[i].live||a->tails[i].token.valid)return -1;
 a->state_values=0;a->calculated=v;return 0;
}
int sln_tail_mode(struct sln_adapter*a,int enabled){unsigned i;if(!a)return -1;for(i=0;i<24;i++)if(a->notes[i].live||a->tails[i].token.valid)return -1;a->retain_tails=(uint8_t)(enabled!=0);return 0;}
int sln_bind(struct sln_adapter*a,struct snv_binding*n,const struct sln_region*r,uint32_t count,struct sln_values v,uint32_t g){
 uint32_t i;unsigned ch;
 if(!a||a->unresolved||!n||n->fault||!n->epochs||!n->shadow||!n->api.enter||!n->api.exit||!n->api.keyon||!r||!count||count>65536||!v.note||!v.control||!g||g<=a->generation)return -1;
 for(i=0;i<24;i++)if(a->notes[i].live||a->tails[i].token.valid)return -1;
 for(i=0;i<count;i++){
  if(r[i].source_program>127||r[i].key_low>r[i].key_high||r[i].key_high>127)return -1;
  for(ch=0;ch<16;ch++)if(r[i].native_program[ch]<-1||r[i].native_program[ch]>127)return -1;
 }
 a->native=n;a->regions=r;a->region_count=count;a->values=v;a->generation=g;a->last_id=n->last_note;a->bound=1;a->fault=0;a->phase=0;a->calculated=0;return 0;
}
struct calculated_call {struct sln_adapter*a;const struct sfl_event*event;uint32_t id;};
static int preflight_call(void*ctx,uint16_t p,uint16_t k,uint16_t vel,uint16_t pan,uint32_t id){
 struct calculated_call*c=ctx;
 if(id!=c->id||k!=c->event->key||vel!=127||pan!=64||p!=(uint16_t)c->a->regions[c->event->region].native_program[c->event->channel])return -1;
 return c->a->calculated->preflight(c->a->values.context,c->event,id);
}
static int allocated_call(void*ctx,struct svl_token t,struct svs_values*out){
 struct calculated_call*c=ctx;return c->a->calculated->allocated(c->a->values.context,c->event,c->id,t,out);
}
int sln_on(void*ctx,uint32_t g,uint32_t id,const struct sfl_event*e){
 struct sln_adapter*a=ctx;const struct sln_region*r;struct svs_values v;int rc;unsigned i;
 if(!a||!a->bound||a->fault||g!=a->generation||!e||e->kind!=SFL_NOTE||!id||id<=a->last_id||e->region>=a->region_count||e->channel>=16)return -1;
 r=&a->regions[e->region];
 if(e->program!=r->source_program||e->sample!=r->sample||e->key<r->key_low||e->key>r->key_high||r->native_program[e->channel]<0)return -1;
 if(!a->calculated&&calculate(a,e,id,0,&v))return -1;
 reap(a);if(a->fault)return -1;
 if(a->calculated){
  struct calculated_call context={a,e,id};struct snv_calculation fn={&context,preflight_call,allocated_call};
  rc=snv_note_on_calculated(a->native,(uint16_t)r->native_program[e->channel],e->key,127,64,&fn,id);
 }else rc=snv_note_on(a->native,(uint16_t)r->native_program[e->channel],e->key,127,64,v,id);
 if(rc<0){
  a->fault=1;
  if(a->native->fault){
   unsigned j;a->unresolved=1;reap(a);
   /* A failed post-claim apply may still have a proven token. Preserve it for
    * owned recovery; unknown effects remain unresolved even after retirement. */
   for(j=0;j<24;j++)if(a->native->valid[j]&&a->native->notes[j].note==id){
    for(i=0;i<24;i++)if(!a->notes[i].live)break;
    if(i<24){a->notes[i].id=id;a->notes[i].event=*e;a->notes[i].live=1;a->notes[i].wheel_gate=0;}
    break;
   }
   a->last_id=id;
  }
  return -1;
 }
 a->last_id=id;if(rc>0){a->dropped++;return 0;}
 reap(a);for(i=0;i<24;i++)if(!a->notes[i].live)break;
 if(i==24){(void)snv_note_off(a->native,id);retire(a,id);a->fault=1;return -1;}
 a->notes[i].id=id;a->notes[i].event=*e;a->notes[i].live=1;a->notes[i].wheel_gate=0;return 0;
}
void sln_off(void*ctx,uint32_t g,uint32_t id){
 struct sln_adapter*a=ctx;unsigned i,j;int rc,locked;
 if(!a||!a->bound||g!=a->generation)return;
 for(i=0;i<24;i++)if(a->notes[i].live&&a->notes[i].id==id){
  locked=a->native->api.enter(a->native->api.opaque);rc=1;
  for(j=0;j<24;j++)if(a->native->valid[j]&&a->native->notes[j].note==id){
   if(svl_owned(a->native->epochs,a->native->notes[j])&&svs_owned(a->native->shadow,a->native->session,j,id)){
    if(a->retain_tails){
     rc=srt_stop_capture_locked(a->native->epochs,a->native->shadow,a->native->masks,a->native->notes[j],&a->tails[j].token);
     if(!rc){a->tails[j].event=a->notes[i].event;a->tails[j].wheel_gate=a->notes[i].wheel_gate;}
    }else rc=sov_stop_locked(a->native->epochs,a->native->shadow,a->native->masks,a->native->notes[j]);
   }
   if(rc>=0)a->native->valid[j]=0;
   break;
  }
  if(locked==1)a->native->api.exit(a->native->api.opaque);
  if(rc<0){a->fault=1;return;} /* Keep ownership for explicit recovery/cancel. */
  if(rc>0)a->stolen++;
  if(rc||!a->retain_tails)retire(a,id);
  a->notes[i].live=0;break;
 }
}
static int refresh_channel(struct sln_adapter*a,unsigned channel){
 unsigned i;int rc;struct svs_values v;reap(a);if(a->fault)return -1;
 for(i=0;i<24;i++)if(a->notes[i].live&&(channel==16||a->notes[i].event.channel==channel)){
  if(calculate(a,&a->notes[i].event,a->notes[i].id,a->notes[i].wheel_gate,&v)){a->fault=1;return -1;}
  rc=snv_apply(a->native,a->notes[i].id,v);if(rc<0){a->fault=1;return -1;}if(rc>0){retire(a,a->notes[i].id);a->notes[i].live=0;a->stolen++;}
 }
 for(i=0;i<24;i++)if(a->tails[i].token.valid&&(channel==16||a->tails[i].event.channel==channel)){
  int locked;
  if(calculate(a,&a->tails[i].event,a->tails[i].token.note,a->tails[i].wheel_gate,&v)){a->fault=1;return -1;}
  locked=a->native->api.enter(a->native->api.opaque);
  rc=srt_apply_locked(a->native->epochs,a->native->shadow,a->native->masks,&a->tails[i].token,v.left,v.right,v.pitch);
  if(rc){retire(a,a->tails[i].token.note);a->tails[i].token.valid=0;}
  if(locked==1)a->native->api.exit(a->native->api.opaque);
 }
 return 0;
}
int sln_refresh_calculated(struct sln_adapter*a,uint32_t g){
 if(!a||!a->bound||a->fault||g!=a->generation||!a->calculated)return -1;
 return refresh_channel(a,16);
}
int sln_reap_calculated(struct sln_adapter*a,uint32_t g){
 if(!a||!a->bound||a->fault||g!=a->generation||!a->calculated)return -1;
 reap(a);return a->fault?-1:0;
}
int sln_refresh(struct sln_adapter*a,uint32_t g,uint32_t phase){
 if(!a||!a->bound||a->fault||g!=a->generation)return -1;
 if(a->calculated)return -1;
 a->phase=phase;return refresh_channel(a,16);
}
int sln_control(void*ctx,uint32_t g,const struct sfl_event*e){
 struct sln_adapter*a=ctx;unsigned i;int rc,wheel;
 if(!a||!a->bound||a->fault||g!=a->generation||!e||e->channel>=16||e->kind==SFL_NOTE||e->kind==SFL_TEMPO)return -1;
 wheel=e->kind==SFL_CONTROLLER&&e->controller==1;
 rc=a->values.control(a->values.context,e);
 if(rc<0||rc>1||(rc==1&&(!wheel||(!a->state_values&&!a->calculated))))return -1;
 if(wheel&&(a->state_values||a->calculated)){
  reap(a);
  for(i=0;i<24;i++){
   if(a->notes[i].live&&a->notes[i].event.channel==e->channel)a->notes[i].wheel_gate=(uint8_t)((e->value&64)!=0);
   if(a->tails[i].token.valid&&a->tails[i].event.channel==e->channel)a->tails[i].wheel_gate=(uint8_t)((e->value&64)!=0);
  }
 }
 return refresh_channel(a,e->channel);
}
void sln_cancel(void*ctx,uint32_t g){
 struct sln_adapter*a=ctx;unsigned i;int live=0;
 if(!a||!a->bound||g!=a->generation)return;
 for(i=0;i<24;i++)if(a->notes[i].live)sln_off(a,g,a->notes[i].id);
 for(i=0;i<24;i++){if(a->tails[i].token.valid)retire(a,a->tails[i].token.note);a->tails[i].token.valid=0;if(a->notes[i].live)live=1;}
 if(!live&&!a->unresolved)a->bound=0; /* Late callbacks from a canceled generation cannot reopen. */
}
