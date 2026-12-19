# SPDX-License-Identifier: MIT
"""Exact-original F in-memory raw2352/ISO integration. No writer or CLI.
Explicit mapping + final runtime ownership are required. This module does not
identify music, activate empty entries, emit media, or claim successful boot.
"""
from pathlib import Path
import hashlib, re, struct, sys
P=Path(__file__).resolve().parents[2]/'astra-common-converter/all65-disc-layout';ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
sys.path.insert(0,str(P.parent/'all65-package'))
import xa_sector as xa
import archive
import loader_index as loader
from psf_trial_media import records, both, bi, new_record
RAW=2352;DATA=2048
# Production identity is not a caller override. Synthetic tests replace these
# module constants only inside their own process; no skip-authentication API.
PROFILE=dict(sha256='4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25',
 total=228064,root_lba=22,bgm_lba=1330,bgm_bytes=13831376,
 wrapper_owned_blank=(214264,214413),track2_index00=214414,track2_index01=214564,
 volume=b'SLPS_01727')
BGM=b'BGM.BIN;1';TARGET=b'SLPS_017.27;1';CNF=b'SYSTEM.CNF;1'
WRAPPER=b'SRWFMOD.EXE;1';CORE=b'FCORE.BIN;1'

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def sectors(n):return (n+DATA-1)//DATA

def cue_geometry(cue):
    need(type(cue)is bytes,'Explicit source cue bytes required')
    try:text=cue.decode('ascii')
    except UnicodeError:raise ValueError('ASCII cue required')
    m=re.fullmatch(r'\s*FILE "([^"\r\n/\\]+)" BINARY\s+TRACK 01 MODE2/2352\s+INDEX 01 00:00:00\s+TRACK 02 AUDIO\s+INDEX 00 (\d\d):(\d\d):(\d\d)\s+INDEX 01 (\d\d):(\d\d):(\d\d)\s*',text)
    need(m is not None,'Exact single-BIN two-track cue shape')
    times=[]
    for j in (2,5):
        mm,ss,ff=map(int,m.groups()[j-1:j+2]);need(ss<60 and ff<75,'Canonical MSF cue');times.append((mm*60+ss)*75+ff)
    need(times==[PROFILE['track2_index00'],PROFILE['track2_index01']],'Unchanged CDDA INDEX00/01 required')
    return dict(file=m[1],index00=times[0],index01=times[1],source_sha256=sha(cue))

def _sector(raw,lba):return raw[lba*RAW:(lba+1)*RAW]
def _shape(s,lba,blank=False):
    need(len(s)==RAW and s[:12]==xa.SYNC and s[12:15]==xa.address(lba)and s[15]==2,'Original Mode2 sector/header shape')
    need(s[16:20]==s[20:24]and s[16]==s[17]==s[19]==0,'Original XA subheader shape')
    need(s[18]==0 if blank else s[18]in(8,9,0x89),'Original Form1 data submode')

def _read(raw,lba,size):
    result=bytearray()
    for i in range(sectors(size)):
        s=_sector(raw,lba+i);_shape(s,lba+i);result+=s[24:2072]
    return bytes(result[:size])

def authenticate(original,cue):
    """Read-only exact-source inventory; unknown or already-modified image rejects."""
    need(type(original)is bytes and len(original)==PROFILE['total']*RAW,'Exact original raw image length')
    need(sha(original)==PROFILE['sha256'],'Exact original raw image SHA256')
    cg=cue_geometry(cue);pvd=xa.validate_sector(_sector(original,16),16)
    need(pvd[:7]==b'\x01CD001\x01'and pvd[40:72].rstrip()==PROFILE['volume'],'ISO PVD identity')
    need(both(pvd,80)==PROFILE['total']and both(pvd,158)==PROFILE['root_lba']and both(pvd,166)==DATA,'ISO PVD/root geometry')
    root=xa.validate_sector(_sector(original,PROFILE['root_lba']),PROFILE['root_lba']);rs,used=records(root);by={}
    for pos,r,name in rs:
        need(name not in by,'Duplicate ISO root name');by[name]=(pos,r)
        need(r[25]in(0,2)and r[26]==r[27]==0 and struct.unpack_from('<H',r,28)[0]==struct.unpack_from('>H',r,30)[0]==1,'No multi-extent/interleaved/multivolume root entries')
        need(both(r,2)+sectors(both(r,10))<=PROFILE['total'],'ISO owner bounds')
        need(not r[25]&2 or name in(b'\0',b'\1'),'Unexpected subdirectory ownership refused')
    need(all(n in by for n in(BGM,TARGET,CNF,b'NULL.DA;1'))and WRAPPER not in by and CORE not in by,'Exact original root required')
    for name in(b'\0',b'\1'):
        need(name in by and both(by[name][1],2)==PROFILE['root_lba']and both(by[name][1],10)==DATA,'Root self/parent geometry')
    owners=sorted((both(r,2),both(r,2)+sectors(both(r,10)),name)for _,r,name in rs if name not in(b'\0',b'\1'))
    need(all(a[1]<=b[0]for a,b in zip(owners,owners[1:])),'Source ISO owner alias')
    _,br=by[BGM];need((both(br,2),both(br,10))==(PROFILE['bgm_lba'],PROFILE['bgm_bytes']),'Original BGM ownership')
    need(both(by[b'NULL.DA;1'][1],2)==cg['index01'],'CDDA ISO extent and INDEX01 agree')
    for lo,hi,name in owners:
        if name!=b'NULL.DA;1':need(hi<=cg['index00'],'Data-file extent crosses CDDA pregap')
    blanklo,blankhi=PROFILE['wrapper_owned_blank'];need(blankhi<cg['index00'],'Preserved final gap sector before CDDA')
    need(all(hi<=blanklo or blankhi<=lo for lo,hi,_ in owners),'Wrapper-tail ownership collision')
    # This is one specifically inherited, known unowned blank span, not a scan
    # looking for arbitrary unused sectors. Every source byte must be blank.
    for lba in range(blanklo,blankhi):
        s=_sector(original,lba);_shape(s,lba,True);need(not any(s[24:2072])and xa.regenerated(s)==s,'Explicit wrapper tail not verified blank')
    old=_read(original,both(br,2),both(br,10));archive.inspect(old,archive.ORIGINAL_SHA)
    _,tr=by[TARGET];target=_read(original,both(tr,2),both(tr,10));need(sha(target)==loader.ORIGINAL_SHA,'Exact source executable')
    _,cr=by[CNF];cnf=_read(original,both(cr,2),both(cr,10));need(cnf.count(TARGET)==1 and WRAPPER not in cnf,'Unambiguous original boot target')
    load=struct.unpack_from('<I',target,0x18)[0];off=2048+loader.INDEX_DESTINATION-load
    need(target[off:off+640]==old[:640],'Original EXE and BGM paired index equality')
    return dict(root=root,rows=rs,by=by,used=used,owners=owners,cue=cg,archive=old,target=target,cnf=cnf)

def _assemble(source,*,mapping_document,banks,core_template,boot_spec):
    mapping,scope=archive.parse_mapping(mapping_document)
    packed,ar=archive.repack(source['archive'],mapping=mapping,banks=banks,scope=scope,alignment=4)
    need(type(core_template)is bytes,'Immutable final linked resident bytes')
    need(type(boot_spec)is dict and set(boot_spec)=={'patches','init_entry','code_ranges','zero_ranges','index_source'},'Explicit final boot ownership fields')
    address=boot_spec['index_source'];need(type(address)is int,'Integer index reservation address');off=address-0x80200000
    need(address%4==0 and 0<=off<=len(core_template)-640,'Explicit640B index reservation in resident')
    need(not any(core_template[off:off+640]),'Index reservation preimage must be640zero bytes')
    # Original immutable template is not edited. Only the explicit zeroed
    # reservation is filled; make_contract separately excludes code and BSS.
    core=core_template[:off]+packed[:640]+core_template[off+640:]
    contract=loader.make_contract(source['target'],core,boot_spec['patches'],init_entry=boot_spec['init_entry'],code_ranges=boot_spec['code_ranges'],zero_ranges=boot_spec['zero_ranges'],index_source=address,index_archive_size=len(packed),archive_policy='repacked-stop')
    need(bytes.fromhex(contract['index_block']['before_hex'])==source['archive'][:640],'Complete old index identity')
    g=loader.generate(contract);wrapper=g['exe'];need(g['code_data_bytes']<=4096,'Owned wrapper code bound')
    br=source['by'][BGM][1];layout=archive.plan_independent_extent(new_archive_bytes=len(packed),resident_bytes=len(core),bgm_start_lba=both(br,2),old_bgm_bytes=both(br,10),other_file_spans=[(lo,hi)for lo,hi,n in source['owners']if n!=BGM],track2_index00=source['cue']['index00'])
    wrapperlo,wrapperhi=PROFILE['wrapper_owned_blank'];need(wrapperlo+sectors(len(wrapper))<=wrapperhi,'Explicit wrapper-tail capacity')
    root=bytearray(source['root']);pos,br=source['by'][BGM];root[pos+2:pos+10]=bi(layout['bgm_extent'][0]);root[pos+10:pos+18]=bi(len(packed));used=source['used']
    entries=[(CORE,layout['fcore_extent'][0],core),(WRAPPER,wrapperlo,wrapper)]
    for name,lba,payload in entries:
        r=new_record(source['by'][TARGET][1],name,lba,len(payload));need(used+len(r)<=DATA,'Root directory capacity');root[used:used+len(r)]=r;used+=len(r)
    cnf=source['cnf'].replace(TARGET,WRAPPER);cp,cr=source['by'][CNF]
    need(sectors(len(cnf))<=sectors(both(cr,10)),'SYSTEM.CNF owned extent capacity')
    root[cp+10:cp+18]=bi(len(cnf))
    files={BGM:(layout['bgm_extent'][0],packed),CORE:(layout['fcore_extent'][0],core),WRAPPER:(wrapperlo,wrapper),CNF:(both(cr,2),cnf)}
    return dict(files=files,root=bytes(root),archive_report=ar,layout=layout,contract=contract,wrapper_code_data_bytes=g['code_data_bytes'])

def _expected_sector(original,lba,payload,last,root=False):
    s=bytearray(_sector(original,lba));need(len(payload)==DATA,'Exact payload sector')
    # Every new independent data file gets its own terminal submode. Header/MSF
    # is never moved/copied from another LBA. Directory keeps original submode.
    if not root:s[16:24]=bytes((0,0,0x89 if last else 8,0))*2
    s[24:2072]=payload
    return xa.regenerated(s)

def _check(original,cue,patches,source,assembled):
    need(type(patches)is dict and all(type(k)is int and type(v)is bytes and len(v)==RAW for k,v in patches.items()),'Immutable sector patch map shape')
    expected={PROFILE['root_lba']:(assembled['root'],False,True)}
    for _,(lo,payload)in assembled['files'].items():
        for i in range(sectors(len(payload))):
            lba=lo+i;need(lba not in expected,'New file/root sector alias');expected[lba]=(payload[i*DATA:(i+1)*DATA].ljust(DATA,b'\0'),i==sectors(len(payload))-1,False)
    need(set(patches)<=set(expected),'Mutation outside explicit file/root sector ownership')
    def sec(lba):return patches.get(lba,_sector(original,lba))
    for lba,(payload,last,isroot)in expected.items():
        s=sec(lba);need(xa.validate_sector(s,lba)==payload,'Sector readback payload or EDC/ECC failure')
        need(s[:16]==_sector(original,lba)[:16],'Physical LBA/MSF changed')
        if isroot:need(s[16:24]==_sector(original,lba)[16:24],'Root subheader changed')
        else:need(s[16:24]==bytes((0,0,0x89 if last else 8,0))*2,'Independent file terminal subheader')
    newroot=xa.validate_sector(sec(PROFILE['root_lba']),PROFILE['root_lba']);rows,_=records(newroot);by={n:(p,r)for p,r,n in rows}
    need(len(by)==len(source['by'])+2 and set(by)==set(source['by'])|{CORE,WRAPPER},'Exact added root entries')
    for name,(pos,oldr)in source['by'].items():
        newpos,r=by[name];need(newpos==pos,'Existing directory record relocated')
        if name not in(BGM,CNF):need(r==oldr,'Unrelated ISO directory entry changed')
        else:
            masked=bytearray(r);masked[2:18]=oldr[2:18];need(bytes(masked)==oldr,'Nonextent directory metadata changed')
    extents=sorted((both(r,2),both(r,2)+sectors(both(r,10)),n)for _,r,n in rows if n not in(b'\0',b'\1'))
    need(all(a[1]<=b[0]for a,b in zip(extents,extents[1:])),'New independent ISO extent alias')
    for name,(lba,payload)in assembled['files'].items():
        _,r=by[name];need(both(r,2)==lba and both(r,10)==len(payload),'Both-endian extent/length readback')
        back=b''.join(sec(lba+i)[24:2072]for i in range(sectors(len(payload))))[:len(payload)];need(back==payload,'ISO file readback differs')
    packed=assembled['files'][BGM][1];core=assembled['files'][CORE][1];contract=assembled['contract'];b=contract['index_block'];off=b['source']-contract['aux_base']
    archive.inspect(packed);need(core[off:off+640]==packed[:640]and sha(core)==contract['aux_sha256'],'Repacked index/resident boot binding')
    need(all(lba<source['cue']['index00']and lba!=PROFILE['wrapper_owned_blank'][1]for lba in patches),'CDDA/preserved final gap mutation')
    need(cue_geometry(cue)==source['cue'],'Cue identity unchanged')
    return dict(status='PASS_IN_MEMORY_SECTOR_AND_BOOT_BINDING',source_sha256=PROFILE['sha256'],source_cue_sha256=sha(cue),changed_sectors=sorted(patches),changed_sector_count=len(patches),preserved_outside_patchmap=True,original_executable_byte_identical=True,all_other_file_lbas_and_bytes_unchanged=True,track2_index00=source['cue']['index00'],track2_index01=source['cue']['index01'],cdda_and_final_gap_byte_identical=True,iso_volume_size_unchanged=True,raw_image_bytes_unchanged=len(original),root_added=[CORE.decode(),WRAPPER.decode()],layout=assembled['layout'],files={n.decode():dict(lba=lba,bytes=len(payload),sha256=sha(payload))for n,(lba,payload)in assembled['files'].items()},mapping=assembled['archive_report']['mapping'],mapping_scope=assembled['archive_report']['scope'],unselected_archive_payloads_byte_identical=True,table_bytes=640,index_sha256=sha(packed[:640]),archive_policy=contract['archive_policy'],wrapper_code_data_bytes=assembled['wrapper_code_data_bytes'],wrapper_owned_bytes=4096,generated_media_saved=False,normal_boot_tested=False)

def plan(original,cue,*,mapping_document,banks,core_template,boot_spec):
    """Return (sector_patch_dict, report), entirely in memory; never save.
    core_template must reserve640zero PROGBITS bytes at index_source, outside
    text/BSS. The resulting copy receives the deterministic repacked table.
    Caller must supply true final link-owned init/hooks/ranges; this routine
    verifies structural/preimage integrity, not runtime/audio acceptance.
    """
    source=authenticate(original,cue);assembled=_assemble(source,mapping_document=mapping_document,banks=banks,core_template=core_template,boot_spec=boot_spec);patches={}
    for name,(lo,payload)in assembled['files'].items():
        for i in range(sectors(len(payload))):
            lba=lo+i;new=_expected_sector(original,lba,payload[i*DATA:(i+1)*DATA].ljust(DATA,b'\0'),i==sectors(len(payload))-1)
            if new!=_sector(original,lba):patches[lba]=new
    lba=PROFILE['root_lba'];new=_expected_sector(original,lba,assembled['root'],False,True)
    if new!=_sector(original,lba):patches[lba]=new
    return patches,_check(original,cue,patches,source,assembled)

def validate(original,cue,patches,*,mapping_document,banks,core_template,boot_spec):
    """Reauthenticate and independently reconstruct expected file-level content.
    Detect missing/additional/tampered sector patches without trusting a report.
    Returns only metadata. Does not apply or save the supplied map.
    """
    source=authenticate(original,cue);assembled=_assemble(source,mapping_document=mapping_document,banks=banks,core_template=core_template,boot_spec=boot_spec)
    return _check(original,cue,patches,source,assembled)
