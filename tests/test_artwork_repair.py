"""Run the shipped PowerShell repair against isolated installation fixtures.

Usage: python test_artwork_repair.py /path/to/pwsh /path/to/repair-bundle /path/to/viewer
"""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile,unittest

PWSH=str(Path(sys.argv[1]).resolve());BUNDLE=Path(sys.argv[2]).resolve();REPO=Path(sys.argv[3]).resolve()
sys.argv=sys.argv[:1]
def quote(value):return "'"+str(value).replace("'","''")+"'"

class RepairTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='aurexa repair test ')
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.bundle=self.root/'repair';shutil.copytree(BUNDLE,self.bundle)
        self.target=self.root/'installed viewer';self.target.mkdir()
        (self.target/'AeloViewer.exe').write_bytes(b'fixture exe')
        path=self.target/'skins/default/textures/textures.xml';path.parent.mkdir(parents=True)
        shutil.copy2(REPO/'indra/newview/skins/default/textures/textures.xml',path)
        self.entries=json.loads((self.bundle/'repair-files.json').read_text())['files']
        for name in ('settings.xml','chat.txt','app_settings/aurexa_audio/soft-pop.wav'):
            p=self.target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'keep user data')

    def run_repair(self,wrapper=''):
        cmd=[PWSH,'-NoProfile','-NonInteractive']
        if wrapper:cmd+=['-Command',wrapper+'; & '+quote(self.bundle/'Repair-AurexaUI.ps1')+' -InstallDir '+quote(self.target)]
        else:cmd+=['-File',str(self.bundle/'Repair-AurexaUI.ps1'),'-InstallDir',str(self.target)]
        return subprocess.run(cmd,capture_output=True,text=True,timeout=60)

    def test_missing_and_damaged_art_then_repeat(self):
        path=self.target/self.entries[0]['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'old artwork')
        result=self.run_repair();self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        for e in self.entries:self.assertEqual(hashlib.sha256((self.target/e['path']).read_bytes()).hexdigest(),e['sha256'])
        backups=list(self.target.glob('Aurexa-UI-backup-*'))
        self.assertEqual(len(backups),1)
        self.assertEqual((backups[0]/self.entries[0]['path']).read_bytes(),b'old artwork')
        for name in ('settings.xml','chat.txt','app_settings/aurexa_audio/soft-pop.wav'):
            self.assertEqual((self.target/name).read_bytes(),b'keep user data')
        result=self.run_repair();self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('already matches',result.stdout)
        self.assertEqual(len(list(self.target.glob('Aurexa-UI-backup-*'))),1)

    def test_damaged_download_is_rejected_before_writes(self):
        (self.bundle/'payload'/self.entries[-1]['path']).write_bytes(b'damaged')
        result=self.run_repair();self.assertEqual(result.returncode,1)
        self.assertIn('download is incomplete',result.stdout)
        self.assertFalse((self.target/self.entries[0]['path']).exists())

    def test_wrong_texture_map_is_rejected(self):
        (self.target/'skins/default/textures/textures.xml').write_text('<textures/>')
        result=self.run_repair();self.assertEqual(result.returncode,1)
        self.assertIn('different or damaged texture map',result.stdout)
        self.assertFalse((self.target/self.entries[0]['path']).exists())

    def test_directory_in_place_of_image_is_rejected(self):
        path=self.target/self.entries[0]['path'];path.mkdir(parents=True)
        result=self.run_repair();self.assertEqual(result.returncode,1)
        self.assertIn('folder is blocking',result.stdout)
        self.assertEqual(list(path.iterdir()),[])

    def test_linked_destination_is_rejected(self):
        outside=self.root/'outside';outside.mkdir()
        path=self.target/'skins/default/textures/aurexa';path.symlink_to(outside,target_is_directory=True)
        result=self.run_repair();self.assertEqual(result.returncode,1)
        self.assertIn('linked folder',result.stdout)
        self.assertEqual(list(outside.iterdir()),[])

    def test_copy_failure_rolls_back_existing_and_new_files(self):
        first=self.target/self.entries[0]['path'];first.parent.mkdir(parents=True,exist_ok=True);first.write_bytes(b'original')
        blocked=self.target/self.entries[2]['path']
        wrapper=r'''function Copy-Item {
 param([string]$LiteralPath,[string]$Destination,[switch]$Force)
 if ($LiteralPath.Contains('payload') -and $Destination -eq BLOCKED) {throw 'Injected copy failure'}
 Microsoft.PowerShell.Management\Copy-Item @PSBoundParameters
}'''.replace('BLOCKED',quote(blocked))
        result=self.run_repair(wrapper);self.assertEqual(result.returncode,1,result.stdout+result.stderr)
        self.assertIn('rolled back',result.stdout)
        self.assertEqual(first.read_bytes(),b'original')
        self.assertFalse((self.target/self.entries[1]['path']).exists())
        self.assertFalse(blocked.exists())

if __name__=='__main__':unittest.main()
