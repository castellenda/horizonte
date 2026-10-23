import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from companion import install
class Key:
 def __init__(self,k):self.k=k
 def __enter__(self):return self
 def __exit__(self,*args):pass
class Registry:
 def __init__(self,values=None):self.values=dict(values or {});self.writes=[]
 def open(self,root,key,reserved=0,access=0):
  k=(key,access&768)
  if k not in self.values:raise FileNotFoundError(key)
  return Key(k)
 def create(self,root,key,reserved=0,access=0):return Key((key,access&768))
 def query(self,key,name):return self.values[key.k],1
 def set(self,key,name,reserved,kind,value):self.values[key.k]=value;self.writes.append(key.k)
 def delete(self,root,key,view,reserved):self.values.pop((key,view))
 def patches(self):return patch.multiple(install.winreg,OpenKey=self.open,CreateKeyEx=self.create,QueryValueEx=self.query,SetValueEx=self.set,DeleteKeyEx=self.delete)
class Registration(unittest.TestCase):
 def fixture(self,base):
  (base/'host_config.json').write_text(json.dumps({'application':'../HorizonteDownloader-1.0.0.2.exe'}))
  (base/'HorizonteCompanionHost.exe').touch()
 def test_clean_user_registers_six_views_and_stable_id(self):
  with tempfile.TemporaryDirectory() as folder:
   base=Path(folder);self.fixture(base);reg=Registry()
   with reg.patches():install.register(base)
   self.assertEqual(len(reg.writes),6)
   m=json.loads((base/'com.horizonte.downloader.json').read_text())
   self.assertEqual(m['allowed_origins'],['chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/'])
   self.assertEqual(Path(m['path']),base/'HorizonteCompanionHost.exe')
 def test_preflight_preserves_other_host_without_partial_writes(self):
  key=install.PREFIXES[-1]+'\\NativeMessagingHosts\\com.horizonte.downloader'
  with tempfile.TemporaryDirectory() as folder:
   base=Path(folder);self.fixture(base);reg=Registry({(key,512):'C:/existing/host.json'})
   with reg.patches(),self.assertRaisesRegex(ValueError,'HOST_ALREADY_REGISTERED'):install.register(base)
   self.assertFalse(reg.writes);self.assertFalse((base/'com.horizonte.downloader.json').exists())
 def test_unregister_preserves_a_host_now_owned_by_another_install(self):
  key=install.PREFIXES[0]+'\\NativeMessagingHosts\\com.horizonte.downloader'
  with tempfile.TemporaryDirectory() as folder:
   base=Path(folder);self.fixture(base);reg=Registry({(key,512):'C:/existing/host.json'})
   with reg.patches():install.register(base,remove=True)
   self.assertEqual(len(reg.values),1)
if __name__=='__main__':unittest.main()
