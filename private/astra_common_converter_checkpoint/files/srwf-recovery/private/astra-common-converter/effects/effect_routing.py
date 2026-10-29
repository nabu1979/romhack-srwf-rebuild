"""Conservative fixed-EXB routing analysis. No mapping of all sends to reverb.
The unread-bus proof checks every IRA, not merely XSEL instructions; values can
also enter Y_REG or address arithmetic. This module never treats an input read
as proof of transfer-function equivalence or a zero mixer table as permanent.
"""
import hashlib,struct
ENCODING='source-scsp-fixed-exb-routing-v1'

def inspect_exb(data):
    if len(data)!=0x540:raise ValueError('unverified EXB geometry')
    reads={};writes={};steps=[]
    for i in range(128):
        a,b,c,d=struct.unpack_from('>4H',data,0x140+i*8)
        ira=(b>>6)&63
        if 32<=ira<48:reads.setdefault(ira-32,[]).append(i)
        if c&0x1000:writes.setdefault((c>>8)&15,[]).append(i)
        steps.append(dict(step=i,ira=ira,xsel=(b>>15)&1,yrl=(c>>3)&1,adrl=(c>>7)&1))
    return dict(encoding=ENCODING,exb_sha256=hashlib.sha256(data).hexdigest(),
        name=data[:32].split(b'\0')[0].decode('ascii'),
        all_ira_mixs_reads={str(k):v for k,v in sorted(reads.items())},
        effect_writes={str(k):v for k,v in sorted(writes.items())},
        microprogram_sha256=hashlib.sha256(data[0x140:]).hexdigest())

def classify(dsp,bus,level):
    if dsp.get('encoding')!=ENCODING or not isinstance(bus,int) or not 0<=bus<16 or not isinstance(level,int)or not 0<=level<8:raise ValueError('routing contract')
    if not level:status='no_source_send';eon=False
    elif str(bus)not in dsp['all_ira_mixs_reads']:status='source_bus_unread_dry';eon=False
    elif bus==1:status='legacy_bus1_binary_eon_approximation';eon=True
    else:status='live_source_bus_requires_separate_effect_mapping';eon=None
    return dict(source_bus=bus,source_level=level,status=status,proposed_eon=eon,
                source_exb_sha256=dsp['exb_sha256'],
                proof_scope='Fixed source microprogram; an external MPROG change invalidates this classification.')

def mixer_after_host(table,overrides):
    """Apply explicit original-host command88 values; never assume a fixed mixer.
    table is the selected 18-entry original mixer. Return words retain 8 bits.
    """
    if len(table)!=18 or any(not isinstance(x,int)or not 0<=x<=255 for x in table):raise ValueError('18 mixer bytes required')
    result=list(table)
    for index,value in overrides:
        if not isinstance(index,int)or not 0<=index<18 or not isinstance(value,int)or not 0<=value<=255:raise ValueError('host mixer override')
        result[index]=value
    return result
