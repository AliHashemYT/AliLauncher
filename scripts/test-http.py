"""End-to-end HTTP/paired-file checks against an isolated desktop launcher."""
import base64
import json
import pathlib
import re
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]


def request(url, body=None, token=None, headers=None):
    fields = dict(headers or {})
    if token:
        fields['Authorization'] = 'Bearer ' + token
    if body is not None:
        fields['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), fields)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def check(condition, name):
    if not condition:
        raise AssertionError(name)


def main():
    with tempfile.TemporaryDirectory(prefix='http-smoke-', dir=ROOT / 'build') as directory:
        with socket.socket() as selection:
            selection.bind(('127.0.0.1', 0))
            port = selection.getsockname()[1]
        url = f'http://127.0.0.1:{port}'
        lan = f'http://127.0.0.1:{port+1}'
        process = subprocess.Popen([str(ROOT / 'build/ps4java-launcher.exe'), '--no-browser', '--port', str(port), '--data', directory], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                try:
                    code, html = request(url + '/')
                    if code == 200:
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('Launcher did not start')
            token = re.search(rb'name="app-token" content="([0-9a-f]+)"', html).group(1).decode()
            check(b'__APP_TOKEN__' not in html, 'token substitution')
            check(request(url + '/api/status')[0] == 401, 'anonymous API rejection')
            check(request(url + '/api/status', token=token, headers={'Origin': 'http://attacker.invalid'})[0] == 400, 'cross-origin rejection')
            check(request(url + '/api/status', token=token, headers={'Host': 'attacker.invalid'})[0] == 400, 'Host rejection')

            def status():
                code, data = request(url + '/api/status', token=token)
                check(code == 200, 'status endpoint')
                return json.loads(data)

            def action(name, params=None, success=True):
                code, data = request(url + '/api/action', {'action': name, 'params': params or {}}, token)
                check(code in (200, 202), 'action accepted')
                accepted = json.loads(data)
                if code == 200:
                    return accepted
                for _ in range(150):
                    code, data = request(url + '/api/job?id=' + accepted['job_id'], token=token)
                    job = json.loads(data)
                    if job['state'] != 'running':
                        check((job['state'] == 'complete') == success, name + ' outcome')
                        while status()['busy']:
                            time.sleep(.01)
                        return job.get('result', job.get('error'))
                    time.sleep(.05)
                raise RuntimeError('Job timed out')

            action('profile.create', {'id': 'test', 'name': 'HTTP test'})
            action('profile.settings', {'id': 'test', 'memory_mb': 2048, 'sensitivity': 1.7})
            check(status()['profiles'][0]['memory_mb'] == 2048, 'profile persistence')
            check(status()['runtime']['native_play_enabled'] is False, 'native launch gate')
            action('controller.install', {'id': 'test'}, success=False)
            # A fixture checks copying/configuration only; it does not create a launchable game or account.
            profile_file = pathlib.Path(directory) / 'instances/test/profile.json'
            fixture = json.loads(profile_file.read_text())
            fixture['loader'] = 'fabric'
            fixture['fabric_loader'] = '0.16.14'
            profile_file.write_text(json.dumps(fixture))
            action('controller.install', {'id': 'test'})
            jar = pathlib.Path(directory) / 'instances/test/game/mods/ps4java-controller-0.1.0.jar'
            check(jar.read_bytes() == (ROOT / 'artifacts/ps4java-controller-0.1.0.jar').read_bytes(), 'controller artifact installation')
            config = json.loads((pathlib.Path(directory) / 'instances/test/game/config/ps4java-controller.json').read_text())
            check(config['sensitivity'] == 1.7 and config['enabled'], 'controller profile configuration')
            action('auth.begin', success=False)
            action('launch.desktop', {'id': 'test'}, success=False)
            action('lan.start')
            check(request(lan + '/api/files/profiles')[0] == 401, 'LAN anonymous rejection')
            code, data = request(lan + '/api/files/pair', {'code': status()['lan']['code'], 'name': 'HTTP integration browser'})
            check(code == 200, 'pair request')
            pair_id = json.loads(data)['request_id']
            check(status()['lan']['pending'][0]['id'] == pair_id, 'local approval required')
            action('lan.approve', {'id': pair_id})
            remote_token = json.loads(request(lan + '/api/files/pair-status?id=' + pair_id)[1])['token']
            check(request(lan + '/api/status', token=remote_token)[0] == 404, 'remote management isolation')
            check(request(lan + '/api/files/profiles', token=remote_token)[0] == 200, 'paired access')
            path = '?id=test&path=mods/proof.txt'
            content = base64.b64encode(b'paired file roundtrip').decode()
            check(request(lan + '/api/files/upload' + path, {'data': content, 'overwrite': False}, remote_token)[0] == 200, 'upload')
            check(request(lan + '/api/files/upload' + path, {'data': content, 'overwrite': False}, remote_token)[0] == 400, 'overwrite protection')
            check(request(lan + '/api/files/download' + path, token=remote_token)[1] == b'paired file roundtrip', 'download')
            check(request(lan + '/api/files/upload?id=test&path=mods/../profile.json', {'data': content}, remote_token)[0] == 400, 'path escape')
            check(request(lan + '/api/files/download?id=test&path=profile.json', token=remote_token)[0] == 400, 'profile metadata exclusion')
            check(request(lan + '/api/files/delete' + path, {}, remote_token)[0] == 200, 'delete')
            action('lan.stop')
            action('lan.start')
            check(request(lan + '/api/files/profiles', token=remote_token)[0] == 401, 'session revoked after stop/restart')
            action('lan.stop')
            action('profile.delete', {'id': 'test'})
            check(status()['profiles'] == [], 'profile cleanup')
            report = {'status': 'passed', 'host': 'windows-x64', 'console_tested': False,
                      'checks': ['local authorization', 'origin/Host policy', 'jobs', 'profiles', 'controller artifact/config', 'auth/native gates', 'pairing approval', 'file roundtrip', 'overwrite/path protection', 'session revocation']}
            (ROOT / 'artifacts/http-report.json').write_text(json.dumps(report, indent=2))
            print('HTTP integration checks passed: profiles, jobs, auth gates, pairing, files and access boundaries')
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    main()
