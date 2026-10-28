import tempfile, unittest
from pathlib import Path
from disc_inventory import inventory

def rec(lba,size,name,flags=0):
 n=33+len(name); n+=(n%2); b=bytearray(n);b[0]=n
 b[2:6]=lba.to_bytes(4,'little');b[6:10]=lba.to_bytes(4,'big');b[10:14]=size.to_bytes(4,'little');b[14:18]=size.to_bytes(4,'big');b[25]=flags;b[32]=len(name);b[33:33+len(name)]=name;return b

def fixture(mode):
 sectors=[bytearray(2048) for _ in range(19)];p=sectors[16];p[:7]=b'\x01CD001\x01';p[40:72]=b'TEST'.ljust(32);p[156:190]=rec(17,2048,b'\0',2)
 r=rec(18,4,b'X.BIN;1');sectors[17][:len(r)]=r;sectors[18][:4]=b'test';out=bytearray()
 for s in sectors:
  b=bytearray(2352);b[15]=mode;b[(16 if mode==1 else 24):(2064 if mode==1 else 2072)]=s;out+=b
 return out
class Tests(unittest.TestCase):
 def test_modes(self):
  for mode in (1,2):
   with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'disc.bin';p.write_bytes(fixture(mode));result=inventory(p,Path(d)/'out');self.assertEqual(result['volume'],'TEST');self.assertEqual((Path(d)/'out/X.BIN').read_bytes(),b'test')
 def test_mirror_rejected(self):
  b=fixture(1);b[17*2352+16+6]=19
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'disc.bin';p.write_bytes(b)
   with self.assertRaises(ValueError):inventory(p)
 def test_missing_volume(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'disc.bin';p.write_bytes(bytes(19*2352))
   with self.assertRaises(ValueError):inventory(p)
if __name__=='__main__':unittest.main()
