"""AliLauncher — created and maintained by AliHashemYT. Security boundary tests."""
from pathlib import Path
import importlib.util,unittest
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('audit',ROOT/'scripts/repository-audit.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AuditTests(unittest.TestCase):
    def test_generated_and_private_files_blocked(self):
        for p in ['a.jar','saves/region/a.mca','.env','launcher-data/accounts.json','a.private.json','a.class']:
            self.assertTrue(m.inspect(p,b'fixture'))
    def test_actual_secret_shape_is_redacted(self):
        secret=('ghp_'+'x'*40).encode();r=m.inspect('src/example.cpp',secret)
        self.assertEqual(r[0]['rule'],'github-credential');self.assertNotIn(secret.decode(),str(r))
    def test_url_fixture_exception_is_exact(self):
        raw=(b'https://'+b'user:pass@api.minecraftservices.com/minecraft/profile')
        path='native/launcher-v231/auth/AuthReference.java'
        self.assertEqual(m.inspect(path,raw+b' AccountSession.allowed(bad)'),[])
        self.assertTrue(m.inspect('src/network.cpp',raw))
        self.assertTrue(m.inspect(path,raw.replace(b'pass@',b'real-secret@')+b' AccountSession.allowed(bad)'))
    def test_fixture_is_not_decompiled_minecraft(self):
        fixture=b'package net.minecraft.server;\n/** Host-only owner fixture. Never packaged. */\nclass MinecraftServer {}'
        self.assertEqual(m.inspect('native/legacy-runtime-v227/reference/forge-stop/net/minecraft/server/MinecraftServer.java',fixture),[])
        self.assertTrue(m.inspect('src/net/minecraft/server/MinecraftServer.java',fixture))
    def test_binary_payload_in_source_not_accepted(self):
        self.assertTrue(m.inspect('src/hidden.cpp',b'a\x00b'))
        self.assertTrue(m.inspect('Icon.png',b'not an image'))
if __name__=='__main__':unittest.main()
