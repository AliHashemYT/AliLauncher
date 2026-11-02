"""AliLauncher — created and maintained by AliHashemYT. Offline policy tests."""
from pathlib import Path
import importlib.util,json,unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('policy',ROOT/'scripts/auth-release-policy.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
POLICY=json.loads((ROOT/'config/auth-registration-policy.json').read_text(encoding='utf8'))
class PolicyTests(unittest.TestCase):
    def test_blank_distributed_example_cannot_sign_in(self):
        with self.assertRaises(ValueError):m.validate((ROOT/'config/account-public.example.ini').read_text(encoding='utf8'),POLICY)
    def test_prism_blocked_even_disguised_as_own(self):
        for provider in ['own','override']:
            text=f'provider={provider}\nprivateDevelopment=true\npublicClientId={POLICY["thirdPartyRegistrations"][0]["clientId"]}\napplicationName=Prism Launcher\nthirdPartyClientId={POLICY["thirdPartyRegistrations"][0]["clientId"]}\nthirdPartyApplicationName=Prism Launcher\n'
            for public in [False,True]:
                with self.assertRaises(ValueError):m.validate(text,POLICY,public)
    def test_own_fixture_is_only_local_validation(self):
        text='publicClientId=11111111-2222-3333-4444-555555555555\napplicationName=AliLauncher\n'
        r=m.validate(text,POLICY)
        self.assertFalse(r['serverApprovalOrOwnershipProven'])
        self.assertFalse(r['distributionAuthorized'])
        with self.assertRaises(ValueError):m.validate(text,POLICY,True)
    def test_private_prism_flag_cannot_override_current_disabled_policy(self):
        text=(ROOT/'config/account-prism-private-test.example.ini').read_text(encoding='utf8')
        with self.assertRaises(ValueError):m.validate(text,POLICY,private_test=True)
        with self.assertRaises(ValueError):m.validate(text,POLICY,public=True,private_test=True)
        with self.assertRaises(ValueError):m.validate(text.replace('Prism Launcher','AliLauncher'),POLICY,private_test=True)
    def test_creator_own_registration_is_development_only_until_review(self):
        result=m.validate((ROOT/'config/account-alilauncher-development.ini').read_text(encoding='utf8'),POLICY)
        self.assertEqual(result['applicationName'],'AliLauncher')
        self.assertFalse(result['serverApprovalOrOwnershipProven'])
        self.assertFalse(result['distributionAuthorized'])
    def test_no_credential_schema(self):
        for key in ['password','refresh_token','access_token','client_secret','device_code']:
            with self.assertRaises(ValueError):m.validate(key+'=synthetic-fixture\n',POLICY)
    def test_duplicate_and_bound(self):
        for text in ['provider=own\nprovider=override\n','#'+'x'*2049]:
            with self.assertRaises(ValueError):m.validate(text,POLICY)
if __name__=='__main__':unittest.main()
