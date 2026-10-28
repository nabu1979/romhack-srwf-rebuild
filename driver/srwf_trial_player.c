#include "srwf_trial_player.h"
static struct stp_player *bound;static unsigned tick_fraction;
static uint16_t gain(unsigned a){unsigned m;if(a>1023)a=1023;m=(a&63)^127;return (uint16_t)(((m<<14)/127)>>(a>>6));}
static int shape(unsigned p,unsigned wave){p&=255;if(wave==0)return (int)p-128;if(wave==1)return p<128?-127:127;if(wave==2)return (int)(p<128?p*2:510-p*2)-127;return 0;}
static int values(struct stp_player *p,const struct stp_note *n,struct svs_values *v){
 const struct srwf_trial_region *r;const struct srwf_trial_keyfit *k=0;const struct stp_channel *c;unsigned i,tl,b,raw,left,right,pan,quiet,pitch,flags,amp=0;int base,w;
 if(n->sample>=21||n->channel>=16||n->velocity>127)return -1;
 r=&srwf_trial_regions[n->sample];c=&p->channels[n->channel];
 for(i=0;i<125;i++)if(srwf_trial_keyfits[i].sample==n->sample&&srwf_trial_keyfits[i].key==n->key){k=&srwf_trial_keyfits[i];break;}
 if(!k)return -1;
 base=255-r->tl+r->bias;if(base<0||base>255)return -1;
 raw=(srwf_trial_velocity[n->velocity]*(unsigned)base)>>8;raw=(raw*c->combined)>>6;if(raw>255)raw=255;tl=255-raw;
 for(b=0;b<2;b++)if(srwf_trial_bend_ranges[b]==r->bend_range)break;
 if(b==2)return -1;
 pitch=((uint32_t)n->pitch*srwf_trial_bend_q12[b][c->bend]+2048)>>12;
 flags=r->reserved;
 if(n->mod){
  unsigned freq=flags>>11,depth=(flags>>8)&7;
  if((depth||((flags>>5)&7))&&freq!=20)return -1;
  if(depth){if(depth!=4||((flags>>1)&3)==3)return -1;w=shape(p->phase>>24,(flags>>1)&3);base=32768+w*8;pitch=(pitch*(unsigned)base+16384)>>15;} /*55cent approx, commonphase*/
  depth=(flags>>5)&7;if(depth){if(((flags>>3)&3)==3)return -1;w=shape(p->phase>>24,(flags>>3)&3)+127;if(w<0)w=0;amp=(unsigned)w>>(7-depth);}
 }
 if(!pitch||pitch>0x3fff)return -1;
 raw=gain(tl*4+amp);raw=r->direct?raw>>(7-r->direct):0;
 pan=c->pan==255?r->pan:c->pan;if(pan>31)return -1;
 quiet=raw>>((pan&15)/2);if(pan&1)quiet-=quiet>>2;if((pan&15)==15)quiet=0;
 left=(pan&16)?raw:quiet;right=(pan&16)?quiet:raw;if(left>0x3fff)left=0x3fff;if(right>0x3fff)right=0x3fff;
 left=left*p->master_left/127;right=right*p->master_right/127;v->left=(uint16_t)left;v->right=(uint16_t)right;v->pitch=(uint16_t)pitch;v->adsr1=k->adsr1;v->adsr2=k->adsr2;return 0;
}
static int on(void *ctx,uint32_t g,uint32_t id,const struct sfsc_event *e){
 struct stp_player*p=ctx;struct stp_note n;struct svs_values v;unsigned i,program;int rc;(void)g;
 if(p->fault||e->program>=12||e->channel>=16||e->sample>=21||srwf_trial_regions[e->sample].source_program!=e->program)return -1;
 program=srwf_trial_vab_program[e->program][e->channel];if(program>=128)return -1;
 for(i=0;i<24;i++)if(!p->notes[i].live)break;
 if(i==24)return -1;
 n.id=id;n.pitch=e->pitch;n.live=1;n.channel=e->channel;n.key=e->key;n.sample=e->sample;n.velocity=e->velocity;n.mod=(srwf_trial_regions[e->sample].reserved&1)?0:1;
 if(values(p,&n,&v))return -1;
 rc=snv_note_on(p->native,(uint16_t)program,e->key,127,64,v,id);if(rc<0)return -1;if(rc>0){p->dropped++;return 0;}p->notes[i]=n;return 0;
}
static void off(void *ctx,uint32_t g,uint32_t id){struct stp_player*p=ctx;unsigned i;(void)g;for(i=0;i<24;i++)if(p->notes[i].live&&p->notes[i].id==id){int r=snv_note_off(p->native,id);if(r>0)p->stolen++;if(r<0)p->fault=1;p->notes[i].live=0;}}
static int refresh(struct stp_player*p,unsigned channel){unsigned i;for(i=0;i<24;i++)if(p->notes[i].live&&(channel==16||p->notes[i].channel==channel)){struct svs_values v;int r;if(values(p,&p->notes[i],&v))return -1;r=snv_apply(p->native,p->notes[i].id,v);if(r<0)return -1;if(r>0){p->notes[i].live=0;p->stolen++;}}return 0;}
static int control(void*ctx,uint32_t g,const struct sfsc_event*e){
 struct stp_player*p=ctx;struct stp_channel*c;unsigned i;(void)g;if(e->channel>=16)return -1;c=&p->channels[e->channel];
 if(e->kind==SFSC_TEMPO)return e->tempo==1000000?0:-1;
 if(e->kind==SFSC_PROGRAM)return 0;
 if(e->kind==SFSC_BEND){if(e->bend<0||e->bend>127)return -1;c->bend=(uint8_t)e->bend;return refresh(p,e->channel);}
 if(e->kind!=SFSC_CONTROLLER)return -1;
 switch(e->controller){case 0:case 32:return e->value? -1:0;case 7:c->volume=e->value;break;case 11:c->expression=e->value;break;
 case 10:c->pan=(uint8_t)(e->value<64?31-e->value/4:e->value/4-16);return refresh(p,e->channel);
 case 1:for(i=0;i<24;i++)if(p->notes[i].live&&p->notes[i].channel==e->channel&&(srwf_trial_regions[p->notes[i].sample].reserved&1))p->notes[i].mod=(e->value&64)!=0;return refresh(p,e->channel);
 default:return -1;}
 c->combined=(uint8_t)((c->volume*c->expression)>>7);return refresh(p,e->channel);
}
static void cancel(void*ctx,uint32_t g){struct stp_player*p=ctx;unsigned i;for(i=0;i<24;i++)if(p->notes[i].live)off(ctx,g,p->notes[i].id);}
void stp_init(struct stp_player*p){unsigned i;volatile uint8_t*z=(volatile uint8_t*)p;if(!p)return;for(i=0;i<sizeof(*p);i++)z[i]=0;p->magic=0x53545031u;}
int stp_start(struct stp_player*p,struct snv_binding*n,const uint8_t*score,uint32_t size){
 struct sfsc_stream s;struct sfp_io io;unsigned i;uint32_t prior_id;int rc;
 if(!p||p->magic!=0x53545031u||!n||n->fault||sfsc_open(&s,score,size,12,21)||s.ppqn!=44100||p->clock.generation==UINT32_MAX)return -1;
 stp_stop(p);if(p->fault)return -1;prior_id=p->clock.id;if(n->last_note>prior_id)prior_id=n->last_note;if(prior_id==UINT32_MAX)return -1;
 p->native=n;p->phase=0;p->paused=0;p->master_left=p->master_right=127;for(i=0;i<24;i++)p->notes[i].live=0;
 for(i=0;i<16;i++){p->channels[i].volume=127;p->channels[i].expression=127;p->channels[i].combined=127;p->channels[i].pan=255;p->channels[i].bend=64;}
 io.context=p;io.on=on;io.off=off;io.control=control;io.cancel=cancel;
 rc=sfp_start(&p->clock,&s,1000000,io,&p->generation);if(rc==0)p->clock.id=prior_id;return rc;
}
int stp_advance_us(struct stp_player*p,uint32_t us,unsigned steps){int r;if(!p||p->magic!=0x53545031u||p->fault)return -1;if(p->paused)return SFP_OK;p->phase+=us*26415u;r=sfp_advance(&p->clock,p->generation,us,steps);if(r<0)return r;if(p->fault||refresh(p,16)){sfp_stop(&p->clock,p->generation);return -1;}return r;}
int stp_pause(struct stp_player*p,int pause){if(!p||p->magic!=0x53545031u||p->fault)return -1;if(pause&&!p->paused)cancel(p,p->generation);p->paused=(uint8_t)(pause!=0);return p->fault?-1:0;}
int stp_master(struct stp_player*p,unsigned l,unsigned r){if(!p||p->magic!=0x53545031u||l>127||r>127)return -1;p->master_left=(uint16_t)l;p->master_right=(uint16_t)r;return refresh(p,16);}
void stp_stop(struct stp_player*p){if(p&&p->magic==0x53545031u){sfp_stop(&p->clock,p->generation);cancel(p,p->generation);}}
int stp_tick_bind(struct stp_player*p){if(p&&(p->magic!=0x53545031u||p->fault))return -1;if(bound&&bound!=p){stp_stop(bound);if(bound->fault)return -1;}bound=p;tick_fraction=0;return 0;}
void srwf_native_tick_dispatch(void){unsigned us;if(!bound)return;tick_fraction+=1000000;us=tick_fraction/60;tick_fraction%=60;(void)stp_advance_us(bound,us,512);}
