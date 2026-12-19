"""Explicit-map F BGM repacker. Returns in-memory bytes; writes no media.
No implicit title matching, all65distribution, empty-slot activation or drop.
"""
import hashlib,struct
ORIGINAL_SHA='300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb'
COUNT=80;TABLE_BYTES=COUNT*8

def need(ok,why):
    if not ok:raise ValueError(why)

def u32(data,off):return struct.unpack_from('<I',data,off)[0]
def sha(data):return hashlib.sha256(data).hexdigest()

def inspect(data,expected_sha256=None):
    if expected_sha256 is not None:need(sha(data)==expected_sha256,'Exact supplied archive identity')
    need(len(data)>=TABLE_BYTES and u32(data,0)==TABLE_BYTES,'F80paired table and first offset640')
    rows=[];previous=TABLE_BYTES
    for entry in range(COUNT):
        pos=entry*8;start=pos+u32(data,pos);end=pos+4+u32(data,pos+4)
        need(TABLE_BYTES<=start<=end<=len(data)and start>=previous,'Ordered nonoverlapping entry bounds')
        need(start%4==0 and end%4==0,'Word-aligned entry extent')
        payload=data[start:end];empty=len(payload)==8
        need(empty or len(payload)>=16,'Eight-byte empty or full record required')
        row=dict(entry=entry,start=start,end=end,size=end-start,empty=empty,sha256=sha(payload))
        if not empty:
            vh=u32(payload,0);vb=4+u32(payload,4)
            need(8<=vh<=vb<=len(payload),'Inner SEQ/VH/VB bounds')
            need(payload[8:12]==b'pQES'and payload[vh:vh+4]==b'pBAV','SEQ/VAB signatures')
            need(vb-vh>=2592,'VH minimum size')
            programs=struct.unpack_from('<H',payload,vh+18)[0];samples=struct.unpack_from('<H',payload,vh+22)[0]
            need(0<programs<=128 and 0<samples<=255,'VAB capacities')
            need(vb-vh==2592+512*programs,'VH geometry')
            need(u32(payload,vh+12)==len(payload)-vh,'VAB total matches exact entry')
            need(sum(struct.unpack_from('<256H',payload,vb-512))*8==len(payload)-vb,'VB sample-size table')
            row.update(seq_bytes=vh-8,vh_bytes=vb-vh,vb_bytes=len(payload)-vb,programs=programs,samples=samples)
        rows.append(row);previous=end
    need(previous==len(data),'No unowned trailing bytes')
    return rows

def make_record(record,vh,vb):
    need(type(record)is int and 0<=record<65,'Explicit SS registration0..64')
    need(len(vh)>=2592 and vh[:4]==b'pBAV'and u32(vh,12)==len(vh)+len(vb),'Supplied staged VAB pair')
    seq=b'pQES'+struct.pack('>IH',1,96)+(500000).to_bytes(3,'big')+bytes([4,2,0,255,47,0,0])+b'SFTR'+bytes([2,record,0,0xa7^record])
    assert len(seq)==28
    return struct.pack('<II',8+len(seq),4+len(seq)+len(vh))+seq+vh+vb

def repack(original,*,mapping,banks,expected_sha256=ORIGINAL_SHA,alignment=2048,scope):
    """mapping={PSarchive_entry:SSrecord}; banks={SSrecord:(VHbytes,VBbytes)}.
    scope must say technical/test or explicitly provided correspondence; it is
    provenance text, NOT proof/authorization of a formal song correspondence.
    """
    need(isinstance(scope,str)and bool(scope.strip()),'Explicit mapping provenance required')
    need(type(mapping)is dict and bool(mapping),'Nonempty explicit mapping required')
    need(type(alignment)is int and alignment>=4 and alignment<=2048 and alignment&(alignment-1)==0,'Bounded power-of-two record alignment')
    old=inspect(original,expected_sha256)
    for entry,record in mapping.items():
        need(type(entry)is int and 0<=entry<COUNT,'PS archive entry bounds')
        need(type(record)is int and 0<=record<65 and record in banks,'Explicit staged source bank')
        need(not old[entry]['empty'],'Original empty entries are preserved, never activated implicitly')
    output=bytearray(TABLE_BYTES);newrows=[]
    for row in old:
        entry=row['entry']
        # Firststart640 preserves the format table-size identity; later records
        # may be sector-aligned. No inferred gap or entry removal.
        if entry:output.extend(bytes((-len(output))%alignment))
        start=len(output);record=mapping.get(entry)
        payload=original[row['start']:row['end']]if record is None else make_record(record,*banks[record])
        output.extend(payload);end=len(output)
        need(end-entry*8-4<=0xffffffff,'Relative32-bit offsets')
        struct.pack_into('<II',output,entry*8,start-entry*8,end-(entry*8+4))
        newrows.append(dict(entry=entry,source_record=record,selected=record is not None,old_start=row['start'],old_end=row['end'],start=start,end=end,payload_sha256=sha(payload)))
    result=bytes(output);after=inspect(result)
    need(len(after)==80 and [r['entry']for r in after if r['empty']]==[r['entry']for r in old if r['empty']],'All original empty entries preserved in order')
    for before,now in zip(old,after):
        i=before['entry']
        if i not in mapping:need(original[before['start']:before['end']]==result[now['start']:now['end']],'Unselected payload byte equality')
        else:need(result[now['start']+28:now['start']+32]==b'SFTR'and result[now['start']+33]==mapping[i],'Exact route marker registration')
    report=dict(scope=scope,formal_mapping_claimed=False,original_sha256=sha(original),archive_sha256=sha(result),original_bytes=len(original),archive_bytes=len(result),record_alignment=alignment,table_bytes=TABLE_BYTES,original_empty_entries=[r['entry']for r in old if r['empty']],mapping=[dict(ps_archive_entry=k,ss_record=v)for k,v in sorted(mapping.items())],unselected_byte_identical=True,index_sha256=sha(result[:TABLE_BYTES]),entries=newrows)
    return result,report

def plan_independent_extent(*,new_archive_bytes,resident_bytes,bgm_start_lba,old_bgm_bytes,other_file_spans,track2_index00):
    """Read-only bounded plan. No assertion of an acceptable cue mapping."""
    need(all(type(x)is int and x>0 for x in [new_archive_bytes,resident_bytes,bgm_start_lba,old_bgm_bytes,track2_index00]),'Positive extent sizes')
    need(resident_bytes%2048==0,'Resident sector alignment')
    new_sectors=(new_archive_bytes+2047)//2048;old_sectors=(old_bgm_bytes+2047)//2048;first=bgm_start_lba+new_sectors;end=first+resident_bytes//2048
    need(end<=bgm_start_lba+old_sectors and end<=track2_index00,'Insufficient old BGM extent before CDDA')
    for lo,hi in other_file_spans:
        need(type(lo)is int and type(hi)is int and 0<=lo<=hi,'Other-file extent')
        need(end<=lo or hi<=bgm_start_lba,'Other ISO file would overlap planned owned range')
    return dict(bgm_extent=[bgm_start_lba,first],bgm_directory_bytes=new_archive_bytes,fcore_extent=[first,end],fcore_directory_bytes=resident_bytes,original_bgm_extent=[bgm_start_lba,bgm_start_lba+old_sectors],remaining_tail_sectors=bgm_start_lba+old_sectors-end,other_file_lbas_unchanged=True,track2_lba_unchanged=True,requires_explicit_directory_rewrite=True,media_emitted=False)

def parse_mapping(document):
    """Explicit JSON-shaped input. A list permits duplicate PS keys to be refused."""
    need(type(document)is dict and set(document)=={'scope','entries'},'Mapping document fields')
    need(type(document['scope'])is str and document['scope'].strip(),'Mapping provenance')
    need(type(document['entries'])is list and 0<len(document['entries'])<=80,'Explicit mapping entries')
    mapping={}
    for row in document['entries']:
        need(type(row)is dict and set(row)=={'ps_archive_entry','ss_record'},'Explicit PS/SS pair fields')
        ps,ss=row['ps_archive_entry'],row['ss_record'];need(type(ps)is int and 0<=ps<80 and type(ss)is int and 0<=ss<65,'Pair bounds')
        need(ps not in mapping,'Duplicate PS replacement refused');mapping[ps]=ss
    return mapping,document['scope']
