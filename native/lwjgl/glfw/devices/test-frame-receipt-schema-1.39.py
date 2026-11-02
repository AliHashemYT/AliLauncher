"""Negative-only frame receipt shapes; never synthesize a console success."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('frame_receipt', Path(__file__).with_name('record-console-1.39.py'))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def main():
    reference_path = ROOT/'artifacts/glfw-java-frame-session-reference.json'
    reference = r.read(reference_path)
    fixture = reference['fixtureJar']
    # This shape exists only to generate malformed unit inputs. It is never
    # accepted, written to a console folder or passed to the full recorder.
    shape = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
             'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
             'callAttempted': True, 'callReturned': True, 'result': 31, 'jarBytes': fixture['bytes'],
             'jarSha256': fixture['sha256'], 'hardwareSource': True, 'nativeOpenCode': 0, 'nativeCloseCode': 0,
             'presentedFrames': 4, 'presentationErrors': 0, 'lastPresentCode': 0, 'padErrors': 0,
             'padConnections': 1, 'completedFrames': 4, 'pendingFlipId': 0, 'nextFlipId': 6,
             'currentBuffer': 1, 'width': 1280, 'height': 720, 'pitch': 1280, 'elapsedMicros': 2000000,
             'videoOutPresented': True, 'controllerEventsVerified': False, 'physicalJavaInputVerified': False,
             'completeLwjglRuntime': False, 'nativePlay': False}
    cases = []
    for key in shape:
        value = deepcopy(shape)
        value.pop(key)
        cases.append(('missing '+key, value))
    for key, item in shape.items():
        if type(item) is int:
            value = deepcopy(shape)
            value[key] = True
            cases.append(('boolean '+key, value))
    for key, item in [('hardwareSource', False), ('nativeOpenCode', 5), ('nativeCloseCode', 16), ('result', 15),
                      ('presentedFrames', 3), ('completedFrames', 5), ('presentationErrors', 1), ('lastPresentCode', 110),
                      ('padErrors', 1), ('padConnections', -1), ('pendingFlipId', 2), ('nextFlipId', 5), ('currentBuffer', 2),
                      ('width', 640), ('height', 360), ('pitch', 1288), ('elapsedMicros', 0), ('elapsedMicros', 2.5),
                      ('videoOutPresented', False), ('completeLwjglRuntime', True), ('nativePlay', True), ('jarSha256', '0'*64)]:
        value = deepcopy(shape)
        value[key] = item
        cases.append(('malformed '+key+(' floating' if type(item) is float else ''), value))
    results = []
    for name, value in cases:
        try:
            r.validate_frame(value, {'fixtureJar': fixture})
        except (ValueError, KeyError) as error:
            results.append({'name': name, 'rejected': True, 'reason': str(error)})
        else:
            raise AssertionError('Malformed shape unexpectedly accepted: '+name)
    if len(results) != 76:
        raise AssertionError('Unexpected negative schema coverage')
    report = {'schema': 1, 'status': 'passed_negative_only_frame_receipt_schema', 'checks': len(results),
              'validator': r.binding(Path(__file__).with_name('record-console-1.39.py')),
              'frameSessionReference': r.binding(reference_path), 'fixtureJar': fixture,
              'inputs': [r.binding(__file__), r.binding(Path(__file__).with_name('record-console-1.39.py')),
                         r.binding(reference_path), r.binding(fixture['path'])], 'results': results,
              'hardwarePositiveAccepted': False, 'newConsoleExecution': False, 'inputTestRepeated': False,
              'consoleTested': False, 'videoOutPresented': False, 'nativePlay': False,
              'scope': '76 malformed/missing/type-confused/PC-source/pending-flip/error/dimension/hash/scope unit shapes '
                       'rejected by the pure frame validator. No positive hardware shape was accepted; '
                       'no full console recorder, console execution or physical USB test was invoked.'}
    target = ROOT/'artifacts/frame-receipt-schema-reference-1.39.json'
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'report': str(target)}))


if __name__ == '__main__':
    main()
