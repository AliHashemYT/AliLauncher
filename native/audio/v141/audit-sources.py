"""Bind public source evidence for the single 1.41 SYSTEM-user AudioOut route."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    out = Path('D:/PS4-Java-Builds/audio-public-source-1.41') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    base = 'https://raw.githubusercontent.com/OpenOrbis/OpenOrbis-PS4-Toolchain/v0.5.4/'
    commit = '248e8f23538b4e57e7ec73ac4bd2eca96f2180b5'
    definitions = [
        ('openorbis-user', base+'include/orbis/_types/user.h', 'include/orbis/_types/user.h'),
        ('openorbis-audio-wav', base+'samples/audio-wav/audio-wav/main.cpp', 'samples/audio-wav/audio-wav/main.cpp'),
        ('openorbis-errors', base+'include/orbis/_types/errors.h', 'include/orbis/_types/errors.h'),
        ('ps4cheatsmanager-main', 'https://raw.githubusercontent.com/bucanero/PS4CheatsManager/'+commit+'/source/main.c', None),
    ]
    sources, content = [], {}
    inputs = [binding(__file__)]
    for name, url, local in definitions:
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0 public-source-audit'}), timeout=35) as response:
            raw = response.read()
        saved = out/(name+'.txt')
        saved.write_bytes(raw)
        text = raw.decode('utf-8')
        row = {'id': name, 'url': url, 'download': binding(saved)}
        inputs.append(row['download'])
        if local:
            sdk = ROOT/'.deps/openorbis-0.5.4'/local
            row['sdkLocalInput'] = binding(sdk)
            row['sdkNormalizedContentMatchesPublicTag'] = sdk.read_bytes().replace(b'\r\n', b'\n') == raw.replace(b'\r\n', b'\n')
            if not row['sdkNormalizedContentMatchesPublicTag']:
                raise ValueError('Public OpenOrbis v0.5.4 source mismatch: '+local)
            inputs.append(row['sdkLocalInput'])
        sources.append(row)
        content[name] = text
    if not re.search(r'#define\s+ORBIS_USER_SERVICE_USER_ID_SYSTEM\s+0xFF\b', content['openorbis-user']):
        raise ValueError('SYSTEM user must be public0xFF')
    expected = 'ORBIS_AUDIO_OUT_PORT_TYPE_MAIN, 0, 256, 48000, ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO'
    sample = content['openorbis-audio-wav']
    cheats = content['ps4cheatsmanager-main']
    if ('OrbisUserServiceUserId userId = ORBIS_USER_SERVICE_USER_ID_SYSTEM;' not in sample or
            'sceAudioOutOpen(userId, '+expected+');' not in sample or
            'sceAudioOutOpen(ORBIS_USER_SERVICE_USER_ID_SYSTEM, '+expected+');' not in cheats):
        raise ValueError('Exact SYSTEM/MAIN route not present in both public samples')
    volume_focus = {}
    for name in ('openorbis-audio-wav', 'ps4cheatsmanager-main'):
        volume_focus[name] = {
            'explicitVolumeCalls': re.findall(r'\bsceAudioOutSetVolume\s*\(', content[name]),
            'explicitFocusCalls': re.findall(r'\bsce\w*Focus\w*\s*\(', content[name]),
        }
        if any(volume_focus[name].values()):
            raise ValueError('Review explicit source volume/focus setup before changing route')
    mapping_path = Path(__file__).parent/'error-mapping-reviewed.json'
    mapping = json.loads(mapping_path.read_text(encoding='utf-8'))
    mapping_binding = binding(mapping_path)
    inputs.append(mapping_binding)
    if (mapping['signed'] != -2137325567 or mapping['hex'] != '0x809b0001' or
            mapping['symbol'] != 'SCE_DEVICE_SERVICE_ERROR_INVALID_USER' or
            mapping['description'] != 'invalid userId argument' or mapping['firmwareCauseProven'] is not False):
        raise ValueError('Reviewed public community mapping changed')
    errors = content['openorbis-errors']
    if '0x809B0001' in errors.upper().replace('0X', '0x'):
        raise ValueError('Review new OpenOrbis error mapping')
    report = {
        'schema': 1, 'adapterVersion': '1.41', 'status': 'verified_public_system_user_route',
        'outputDirectory': str(out), 'sources': sources, 'inputs': inputs,
        'chosenUserId': 255, 'chosenUserMacro': 'ORBIS_USER_SERVICE_USER_ID_SYSTEM',
        'port': 'ORBIS_AUDIO_OUT_PORT_TYPE_MAIN', 'index': 0, 'blockFrames': 256,
        'sampleRate': 48000, 'format': 'ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO',
        'publicSampleVolumeFocusAudit': volume_focus,
        'explicitVolumeOrFocusSetupAdded': False,
        'initializationRetained': 'Existing user-service initialization precedes the adapter; adapter retains AUDIOOUT module load and AudioOutInit.',
        'observed140OpenError': {
            'signed': -2137325567, 'hex': '0x809b0001',
            'publicCommunityMapping': 'SCE_DEVICE_SERVICE_ERROR_INVALID_USER',
            'shortError': 'CE-32975-6', 'description': 'invalid userId argument',
            'source': mapping['source'], 'verifiedRow': mapping['verifiedRow'],
            'reviewMethod': mapping['reviewMethod'], 'reviewedMappingInput': mapping_binding,
            'independentOfficialOrOpenOrbisDefinitionFound': False,
            'firmwareCauseProven': False,
            'mappingScope': 'Public community table identifies the device-service error; it does not prove why this AudioOut call failed.',
        },
        'reason': 'Both versioned public AudioOut examples select SYSTEM255 with the exact existing PCM parameters. 1.41 changes only user selection and failure-accounting fields; no fallback probes.',
        'consoleTested': False, 'audioOutPcmSubmitted': False, 'audibleToneConfirmed': False,
        'javaOpenALVerified': False, 'nativePlay': False,
    }
    data = json.dumps(report, indent=2)+'\n'
    (out/'source-report.json').write_text(data, encoding='utf-8')
    target = ROOT/'artifacts/audio-source-reference-1.41.json'
    target.write_text(data, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'chosenUserId': 255, 'report': str(target)}))


if __name__ == '__main__':
    main()
