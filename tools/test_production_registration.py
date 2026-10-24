import json,tempfile,unittest,winreg
from pathlib import Path
from unittest.mock import patch
from companion import install
class Key:
 def __init__(self,k):self.k=k
 def __enter__(self):return self
 def __exit__(self,*a):pass
class Registry:
 def __init__(self,values=None):self.values=dict(values or {});self.writes=[]
 def open(self,h,key,reserved=0,access=0):
  k=(h,key,access&768)
  if k not in self.values:raise FileNotFoundError(key)
  return Key(k)
 def create(self,h,key,reserved=0,access=0):return Key((h,key,access&768))
 def query(self,k,name):return self.values[k.k],winreg.REG_SZ
 def set(self,k,name,reserved,kind,value):self.values[k.k]=value;self.writes.append(k.k)
 def delete(self,h,key,view,reserved):self.values.pop((h,key,view),None)
 def patches(self):return patch.multiple(install.winreg,OpenKey=self.open,CreateKeyEx=self.create,QueryValueEx=self.query,SetValueEx=self.set,DeleteKeyEx=self.delete)
class Registration(unittest.TestCase):
 def fixture(self,base):
  base.mkdir(parents=True,exist_ok=True)
  (base/'host_config.json').write_text(json.dumps({'application':'../HorizonteDownloader-1.0.0.5.exe'}))
  (base/'HorizonteCompanionHost.exe').write_bytes(b'MZfake host test')
  (base.parent/'HorizonteDownloader-1.0.0.5.exe').write_bytes(b'MZfake app test')
 def key(self,h=winreg.HKEY_CURRENT_USER,view=512):return (h,install.PREFIXES[-1]+'\\NativeMessagingHosts\\'+install.HOST_NAME,view)
 def run_case(self,callback):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);base=root/'new/companion';self.fixture(base);reg=Registry()
   with reg.patches(),patch.object(install,'backup_dir',return_value=root/'backups'):callback(root,base,reg)
 def test_clean_registration(self):
  def case(root,base,reg):
   result=install.register(base,repair_stale=True);self.assertEqual(len(reg.writes),6)
   m=json.loads((base/(install.HOST_NAME+'.json')).read_text());self.assertEqual(m['allowed_origins'],[install.ORIGIN]);self.assertTrue(Path(result['backup']).is_file())
  self.run_case(case)
 def test_stale_repair_with_prior_values_backup(self):
  def case(root,base,reg):
   reg.values[self.key()]=str(root/'missing/host.json');before=dict(reg.values);result=install.register(base,repair_stale=True)
   saved=json.loads(Path(result['backup']).read_text());self.assertEqual(next(row['previous']['value'] for row in saved['plan']['registrations'] if row['previous']),next(iter(before.values())));self.assertEqual(result['changed_values'],6)
  self.run_case(case)
 def test_stale_requires_explicit_repair(self):
  def case(root,base,reg):
   reg.values[self.key()]=str(root/'missing/host.json')
   with self.assertRaisesRegex(ValueError,'HOST_ALREADY_REGISTERED'):install.register(base)
   self.assertFalse(reg.writes)
  self.run_case(case)
 def test_valid_other_installation_preserved(self):
  def case(root,base,reg):
   other=root/'valid/companion';self.fixture(other);manifest=other/(install.HOST_NAME+'.json');manifest.write_text(json.dumps(dict(name=install.HOST_NAME,type='stdio',path=str(other/'HorizonteCompanionHost.exe'),allowed_origins=[install.ORIGIN])))
   reg.values[self.key()]=str(manifest)
   with self.assertRaisesRegex(ValueError,'HOST_ALREADY_REGISTERED'):install.register(base,repair_stale=True)
   self.assertFalse(reg.writes);self.assertFalse((base/(install.HOST_NAME+'.json')).exists())
  self.run_case(case)
 def test_corrupt_own_manifest_repaired_and_id_authorized(self):
  def case(root,base,reg):
   m=base/(install.HOST_NAME+'.json');m.write_text('{broken');reg.values[self.key()]=str(m)
   result=install.register(base,repair_stale=True);self.assertEqual(json.loads(m.read_text())['allowed_origins'],[install.ORIGIN]);self.assertEqual(json.loads(Path(result['backup']).read_text())['owned_manifest_before'],'{broken')
  self.run_case(case)
 def test_backup_failure_prevents_all_writes(self):
  def case(root,base,reg):
   with patch.object(install,'backup_dir',side_effect=OSError('unwritable backup')),self.assertRaises(OSError):install.register(base,repair_stale=True)
   self.assertFalse(reg.writes);self.assertFalse((base/(install.HOST_NAME+'.json')).exists())
  self.run_case(case)
 def test_valid_machine_registration_preserved(self):
  def case(root,base,reg):
   other=root/'machine/companion';self.fixture(other);m=other/(install.HOST_NAME+'.json');m.write_text(json.dumps(dict(name=install.HOST_NAME,type='stdio',path=str(other/'HorizonteCompanionHost.exe'),allowed_origins=[install.ORIGIN])))
   reg.values[self.key(winreg.HKEY_LOCAL_MACHINE)]=str(m)
   with self.assertRaisesRegex(ValueError,'HOST_MACHINE_REGISTRATION_IN_USE'):install.register(base,repair_stale=True)
   self.assertFalse(reg.writes)
  self.run_case(case)
 def test_uninstall_preserves_other_owner_and_qa_keys(self):
  def case(root,base,reg):
   old=self.key();reg.values[old]=str(root/'other.json');qa=(old[0],old[1]+'.qa091224',old[2]);reg.values[qa]='qa unchanged'
   before=dict(reg.values);install.register(base,remove=True);self.assertEqual(reg.values,before)
  self.run_case(case)
 def test_partial_write_failure_rolls_back(self):
  def case(root,base,reg):
   reg.values[self.key()]=str(root/'missing.json');before=dict(reg.values);calls=[]
   def fail_fourth(*args):
    calls.append(1)
    if len(calls)==4:raise OSError('simulated registry failure')
    reg.set(*args)
   with patch.object(install.winreg,'SetValueEx',side_effect=fail_fourth),self.assertRaises(OSError):install.register(base,repair_stale=True)
   self.assertEqual(reg.values,before);self.assertFalse((base/(install.HOST_NAME+'.json')).exists())
  self.run_case(case)
 def test_shared_32_64_views_register_and_unregister(self):
  class Shared(Registry):
   def open(self,h,key,reserved=0,access=0):return super().open(h,key,reserved,access&~768)
   def create(self,h,key,reserved=0,access=0):return super().create(h,key,reserved,access&~768)
   def delete(self,h,key,view,reserved):
    k=(h,key,0)
    if k not in self.values:raise FileNotFoundError(key)
    del self.values[k]
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);base=root/'companion';self.fixture(base);reg=Shared()
   with reg.patches(),patch.object(install,'backup_dir',return_value=root/'backups'):
    install.register(base,repair_stale=True);self.assertEqual(len(reg.values),3)
    install.register(base,remove=True);self.assertFalse(reg.values)
if __name__=='__main__':unittest.main()
