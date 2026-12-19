"""Fail-closed identity gate for the selected SS-to-PS1 music conversion.
Analysis/audition can name candidates separately. A release conversion must call
this gate and must never infer an archive ordinal from user_label.
"""
import hashlib

class IdentityError(ValueError): pass

def require_identity(manifest, archive):
    t=manifest.get('trial',{})
    if t.get('identity_verified') is not True:
        raise IdentityError('selected song identity not verified')
    if t.get('title')!='正調 ミオのじょんがら節':
        raise IdentityError('wrong selected title')
    record=t.get('archive_record')
    if isinstance(record,bool) or not isinstance(record,int) or record<0:
        raise IdentityError('explicit archive record required')
    evidence=t.get('identity_evidence')
    if not isinstance(evidence,list) or not evidence or any(not isinstance(e,str) or not e.strip() for e in evidence):
        raise IdentityError('positive identity evidence required')
    expected=t.get('source_archive_sha256')
    if not isinstance(expected,str) or hashlib.sha256(archive).hexdigest()!=expected:
        raise IdentityError('source archive hash mismatch')
    if len(archive)<16:
        raise IdentityError('truncated archive')
    size=int.from_bytes(archive[:4],'big')
    if size%16 or size>len(archive) or record>=size//16:
        raise IdentityError('record outside archive table')
    if t.get('sequence_bank_song')!=0:
        raise IdentityError('bank song not explicitly verified as zero')
    return record
