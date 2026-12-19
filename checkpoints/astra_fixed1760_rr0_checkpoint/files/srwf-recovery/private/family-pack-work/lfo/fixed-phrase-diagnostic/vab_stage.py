"""Pure private record14 VAB proposal. No I/O to media, no in-place changes.

Call stage() only with hash-authenticated baseline plus independently validated
phrase bytes and route plan. CPU VH+sample body are returned separately. This
is not native SPU allocation, ownership, gameplay or audio verification.
"""
import hashlib, struct
import route_plan as route
sha=lambda b:hashlib.sha256(b).hexdigest()
BASE_VB='d6d3a5b984bb2651648a97fd6578b37aedcafcdf82dd3427b2eefe81526820a0'

def stage(vh,vb,clips,plan):
    if sha(vh)!=route.EXPECTED_VH or sha(vb)!=BASE_VB:raise ValueError('baseline VAB identity')
    if len(clips)!=len(plan['routes']) or not clips:raise ValueError('clip/route cardinality')
    fields=list(struct.unpack_from('<4sIIIHHHHBBBBI',vh))
    magic,version,_,total,_,progs,tones,samples,*_=fields
    if (magic,version,progs,tones,samples,len(vb),total)!=(b'pBAV',7,17,20,17,95088,len(vh)+len(vb)):
        raise ValueError('baseline VAB geometry')
    program=bytearray(vh[32:2080]);old_tones=vh[2080:2080+512*progs]
    table=bytearray(vh[2080+512*progs:])
    if len(table)!=512 or len(vh)!=32+2048+progs*512+512:raise ValueError('header layout')
    if sum(struct.unpack_from('<256H',table))*8!=len(vb):raise ValueError('baseline size table')
    base_prog=program[13*16:14*16];base_tone=old_tones[13*512:13*512+32]
    if base_prog[0]!=1 or struct.unpack_from('<4H',base_tone,16)!=(0x0cff,0x5fec,13,14):
        raise ValueError('unrecognized source tone')
    extra=bytearray();appended=bytearray()
    for i,(clip,entry) in enumerate(zip(clips,plan['routes'])):
        pid=progs+i;sid=samples+i
        if entry['derived_native_program']!=pid or entry['derived_sample']!=sid or entry['key']!=78:raise ValueError('route binding')
        if len(clip)!=entry['proposed_adpcm_bytes'] or len(clip)%16 or len(clip)//8>65535:raise ValueError('clip length')
        if clip[0]>>4!=0 or clip[-16:]!=bytes([0,1])+bytes(14):raise ValueError('clip boundary')
        if any(clip[j+1]!=0 for j in range(0,len(clip)-16,16)):raise ValueError('unexpected loop/end flag')
        if any(program[pid*16:pid*16+16]):raise ValueError('native program occupied')
        program[pid*16:pid*16+16]=base_prog
        tone=bytearray(base_tone);tone[6]=tone[7]=entry['key']
        struct.pack_into('<HH',tone,20,pid,sid+1)
        extra+=tone+bytes(512-len(tone));struct.pack_into('<H',table,2*(sid+1),len(clip)//8)
        appended+=clip
    newvb=vb+appended;newvh=bytearray(vh[:32]+program+old_tones+extra+table)
    struct.pack_into('<I',newvh,12,len(newvh)+len(newvb));struct.pack_into('<HHH',newvh,18,progs+len(clips),tones+len(clips),samples+len(clips))
    if len(newvb)!=95088+plan['sample_bytes'] or sum(struct.unpack_from('<256H',table))*8!=len(newvb):raise ValueError('new size sum')
    return bytes(newvh),bytes(newvb),{'status':'PRIVATE_MEMORY_ONLY_NOT_INSTALLED',
      'baseline_vh_sha256':sha(vh),'baseline_vb_sha256':sha(vb),'vh_sha256':sha(newvh),'vb_sha256':sha(newvb),
      'programs':progs+len(clips),'tones':tones+len(clips),'samples':samples+len(clips),
      'vh_bytes':len(newvh),'vb_bytes':len(newvb),'old_vb_prefix_exact':newvb[:len(vb)]==vb,
      'source_tone_retained':True,'target_pitch':plan['native_pitch'],
      'limits':['No native allocator/resident reverb/SE-coexistence proof.','No gameplay, actual sound or quality acceptance.']}
