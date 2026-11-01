"""Cache each layer note's physical voice without changing note iteration order."""
def generate(source,header):
    old='uint8_t live,wheel_gate;'
    if header.count(old)!=1:raise ValueError('layer header shape')
    header=header.replace(old,'uint8_t live,wheel_gate,physical_voice;')
    header=header.replace('struct sln_tail {','/* Cache occupies former padding; notes remain in their original iteration order. */\ntypedef char sln_voice_cache_preserves_size[(sizeof(struct sln_note)==32)?1:-1];\nstruct sln_tail {')
    start=source.index('static void reap(');end=source.index('static int calculate(',start)
    source=source[:start]+'''static void reap(struct sln_adapter*a){
 unsigned i,j;int locked=a->native->api.enter(a->native->api.opaque);
 for(i=0;i<24;i++)if(a->notes[i].live){
  j=a->notes[i].physical_voice;
  if(j>=24){a->fault=1;a->unresolved=1;continue;}
  if(a->native->valid[j]&&a->native->notes[j].note==a->notes[i].id&&
     svl_owned(a->native->epochs,a->native->notes[j])&&
     svs_owned(a->native->shadow,a->native->session,j,a->notes[i].id))continue;
  if(a->native->valid[j]&&a->native->notes[j].note==a->notes[i].id)a->native->valid[j]=0;
  retire(a,a->notes[i].id);a->notes[i].live=0;a->stolen++;
 }
 for(i=0;i<24;i++)if(a->tails[i].token.valid&&!srt_owned_locked(a->native->epochs,a->native->shadow,a->native->masks,&a->tails[i].token)){retire(a,a->tails[i].token.note);a->tails[i].token.valid=0;}
 if(locked==1)a->native->api.exit(a->native->api.opaque);
}
static unsigned physical_voice(const struct sln_adapter*a,uint32_t id){
 unsigned v;for(v=0;v<24;v++)if(a->native->valid[v]&&a->native->notes[v].note==id)return v;
 return 24;
}
'''+source[end:]
    def replace(old,new,n=1):
        nonlocal source
        if source.count(old)!=n:raise ValueError('layer source shape: '+old)
        source=source.replace(old,new)
    replace('struct svs_values v;int rc;unsigned i;','struct svs_values v;int rc;unsigned i,pv;')
    replace('if(i<24){a->notes[i].id=id;', 'if(i<24){a->notes[i].physical_voice=(uint8_t)j;a->notes[i].id=id;')
    replace('if(i==24){(void)snv_note_off(a->native,id);','pv=physical_voice(a,id);\n if(i==24||pv==24){(void)snv_note_off(a->native,id);')
    replace('a->notes[i].wheel_gate=0;return 0;', 'a->notes[i].wheel_gate=0;a->notes[i].physical_voice=(uint8_t)pv;return 0;')
    start=source.index('void sln_off(');end=source.index('static int refresh_channel(',start)
    part=source[start:end]
    old='for(j=0;j<24;j++)if(a->native->valid[j]&&a->native->notes[j].note==id){'
    if part.count(old)!=1:raise ValueError('off lookup shape')
    part=part.replace(old,'j=a->notes[i].physical_voice;\n  if(j>=24){a->fault=1;a->unresolved=1;if(locked==1)a->native->api.exit(a->native->api.opaque);return;}\n  if(a->native->valid[j]&&a->native->notes[j].note==id){')
    old='   break;\n  }\n  if(locked==1)'
    if part.count(old)!=1:raise ValueError('off break shape')
    part=part.replace(old,'  }\n  if(locked==1)')
    return source[:start]+part+source[end:],header
