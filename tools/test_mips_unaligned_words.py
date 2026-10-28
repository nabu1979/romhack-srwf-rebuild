import unittest
from mips_unaligned_words import merge
class Merges(unittest.TestCase):
 def test_independent_byte_oracle(self):
  for old in (0,0xffffffff,0x12345678):
   for word in (0,0xffffffff,0x89abcdef):
    for k in range(4):
     for op in (34,38,42,46):
      a=bytearray(old.to_bytes(4,'little'));b=word.to_bytes(4,'little')
      if op==34:a[3-k:4]=b[:k+1]
      elif op==38:a[:4-k]=b[k:4]
      elif op==42:a[:k+1]=b[3-k:4]
      else:a[k:4]=b[:4-k]
      self.assertEqual(merge(op,old,word,k),int.from_bytes(a,'little'))
 def test_load_pair(self):
  data=bytes(range(8))
  for address in range(4):
   hi=address+3;left=int.from_bytes(data[hi&~3:(hi&~3)+4],'little');right=int.from_bytes(data[:4],'little')
   result=merge(38,merge(34,0xaabbccdd,left,hi&3),right,address)
   self.assertEqual(result,int.from_bytes(data[address:address+4],'little'))
 def test_store_pair(self):
  for address in range(4):
   data=bytearray(range(8));expected=data.copy();expected[address:address+4]=b'ABCD';word=int.from_bytes(b'ABCD','little')
   for op,at in [(42,address+3),(46,address)]:
    base=at&~3;old=int.from_bytes(data[base:base+4],'little');data[base:base+4]=merge(op,old,word,at&3).to_bytes(4,'little')
   self.assertEqual(data,expected)
if __name__=='__main__':unittest.main()
