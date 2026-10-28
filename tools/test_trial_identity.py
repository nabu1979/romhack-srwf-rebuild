import hashlib,unittest
from trial_identity import require_identity,IdentityError
class TestIdentity(unittest.TestCase):
 def setUp(self):
  self.data=(16).to_bytes(4,'big')+bytes(12)
  self.manifest={'trial':{'title':'正調 ミオのじょんがら節','user_label':32,'identity_verified':True,'archive_record':0,'sequence_bank_song':0,'source_archive_sha256':hashlib.sha256(self.data).hexdigest(),'identity_evidence':['synthetic test only']}}
 def test_explicit(self):self.assertEqual(require_identity(self.manifest,self.data),0)
 def test_no_label_fallback(self):
  del self.manifest['trial']['archive_record']
  with self.assertRaises(IdentityError):require_identity(self.manifest,self.data)
 def test_pending(self):
  self.manifest['trial']['identity_verified']=False
  with self.assertRaises(IdentityError):require_identity(self.manifest,self.data)
 def test_wrong_hash(self):
  with self.assertRaises(IdentityError):require_identity(self.manifest,self.data+b'x')
 def test_no_evidence(self):
  self.manifest['trial']['identity_evidence']=[]
  with self.assertRaises(IdentityError):require_identity(self.manifest,self.data)
if __name__=='__main__':unittest.main()
