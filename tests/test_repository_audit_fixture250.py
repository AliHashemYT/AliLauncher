"""AliLauncher by AliHashemYT: exact synthetic fixture exception stays narrow."""
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('repository_audit250',ROOT/'scripts/repository-audit.py')
AUDIT=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(AUDIT)
PATH='native/launcher-v250/services/RuntimeRecoveryReference.java'

class FixtureAuditTests(unittest.TestCase):
    def test_exact_reviewed_fixture_is_not_a_credential(self):
        self.assertFalse(AUDIT.inspect(PATH,(ROOT/PATH).read_bytes()))
    def test_mutating_source_requires_new_review(self):
        data=(ROOT/PATH).read_bytes()+b'\n// changed source\n'
        self.assertIn('jwt-credential',[r['rule'] for r in AUDIT.inspect(PATH,data)])
    def test_same_fixture_elsewhere_is_still_flagged(self):
        self.assertIn('jwt-credential',[r['rule'] for r in AUDIT.inspect('other.java',(ROOT/PATH).read_bytes())])
    def test_other_credential_patterns_still_fail(self):
        data=b'gh'+b'p_'+b'A'*40
        self.assertIn('github-credential',[r['rule'] for r in AUDIT.inspect(PATH,data)])

if __name__=='__main__':unittest.main()
