"""Exercise only the production OpenAL shutdown helper with symbolic operations.

No complete summary, identity, hardware receipt, FTP session, or native execution
is constructed. Accepted cases establish parser grammar behavior only.
"""
import ast
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
VALIDATOR = ROOT / 'native/gpu/window-delivery-v148/record.py'


def binding(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    return dict(path=str(path), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def operation(name, stage=0, code=0):
    return dict(operation=name, stage=stage, code=code)


def symbolic_shutdown(*, wait=True, delayed=False, retry=False, trywait=None,
                      interleaved=False):
    rows = []

    def emit(name, stage=0, code=0):
        rows.append(operation(name, stage, code))

    def semaphore(name, result=0, error=123):
        emit('openal-sem-' + name)
        emit('openal-sem-' + name, 1, result)
        emit('openal-sem-' + name + '-errno', 1, error)

    semaphore('init')
    if not delayed:
        emit('openal-event-thread')
    if trywait is not None:
        semaphore('trywait', *trywait)
    if wait:
        emit('openal-event-wait')
        if retry:
            semaphore('wait', -1, 4)
        emit('openal-sem-wait')
    emit('openal-deinit')
    emit('openal-deinit-array')
    emit('openal-deinit-waitmix')
    emit('openal-deinit-waitmix', 1)
    emit('openal-deinit-array', 1, 1)
    emit('openal-deinit-events')
    emit('openal-event-stop')
    emit('openal-event-kill-enqueue')
    emit('openal-event-kill-enqueue', 1)
    emit('openal-event-stop-post')
    emit('openal-sem-post')
    emit('openal-sem-post', 1)

    def worker_completion():
        if delayed:
            emit('openal-event-thread')
        if wait:
            emit('openal-sem-wait', 1)
            emit('openal-sem-wait-errno', 1, 123)
            emit('openal-event-wait', 1)
        emit('openal-event-kill', 1)
        emit('openal-event-thread', 1)

    if interleaved:
        # The awakened worker may finish while the posting wrapper is logging.
        worker_completion()
    emit('openal-sem-post-errno', 1, 123)
    emit('openal-event-stop-post', 1)
    emit('openal-event-join')
    if not interleaved:
        worker_completion()
    emit('openal-event-join', 1)
    emit('openal-event-stop', 1)
    emit('openal-deinit-events', 1)
    emit('openal-deinit-backend')
    emit('java-audio-pcm-close')
    emit('openal-deinit-backend', 1)
    emit('openal-deinit', 1)
    semaphore('destroy')
    return rows


def main():
    inputs = {}

    def bind(path, expected=None):
        row = binding(path)
        if expected is not None:
            assert row == expected, 'Changed bound source: ' + row['path']
        inputs[row['path']] = row
        return row

    bind(__file__)
    validator_binding = bind(VALIDATOR)
    source = VALIDATOR.read_text()
    tree = ast.parse(source, filename=str(VALIDATOR))
    helper = next(node for node in tree.body
                  if isinstance(node, ast.FunctionDef)
                  and node.name == 'validate_openal_shutdown')

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    namespace = {'require': require}
    exec(compile(ast.Module(body=[helper], type_ignores=[]), str(VALIDATOR), 'exec'), namespace)
    validate = namespace['validate_openal_shutdown']
    build_path = ROOT / 'artifacts/gpu-openal-semaphore-build-1.21.json'
    build = json.loads(build_path.read_text())
    bind(build_path)
    bind(build['traceManifest']['path'], build['traceManifest'])
    for row in build['replacements']:
        bind(row['source']['path'], row['source'])
    for name in ('openal_sem.h', 'openal_trace.h'):
        bind(ROOT / 'native/gpu/openal-v121' / name)
    errno_path = ROOT / '.deps/openorbis-0.5.4/include/bits/errno.h'
    bind(errno_path)
    constants = dict(re.findall(r'#define\s+(EINTR|EAGAIN)\s+(\d+)', errno_path.read_text()))
    assert constants == {'EINTR': '4', 'EAGAIN': '35'}
    cases = []

    def check(name, rows, accepted):
        try:
            validate(rows)
        except ValueError as error:
            assert not accepted, name + ': unexpected rejection: ' + str(error)
            cases.append(dict(name=name, expected='rejected', result='rejected', reason=str(error)))
        else:
            assert accepted, name + ': malformed symbolic operations accepted'
            cases.append(dict(name=name, expected='accepted', result='accepted'))

    baseline = symbolic_shutdown()
    check('ordinary_wait_and_join', baseline, True)
    check('delayed_worker_first_runs_during_join', symbolic_shutdown(wait=False, delayed=True), True)
    check('early_worker_consumes_kill_without_wait', symbolic_shutdown(wait=False), True)
    check('worker_result_and_errno_interleave_with_post_result_and_errno',
          symbolic_shutdown(interleaved=True), True)
    check('EINTR_wait_retries_then_succeeds', symbolic_shutdown(retry=True), True)
    check('optional_trywait_EAGAIN_uses_target_errno_35',
          symbolic_shutdown(trywait=(-1, 35)), True)
    check('optional_trywait_success_preserves_stale_errno',
          symbolic_shutdown(trywait=(0, 123)), True)
    early_kill = symbolic_shutdown(wait=False)
    finished = [x for x in early_kill if x['operation'] == 'openal-event-kill'
                or (x['operation'] == 'openal-event-thread' and x['stage'] == 1)]
    early_kill = [x for x in early_kill if x not in finished]
    position = next(i for i, x in enumerate(early_kill)
                    if x['operation'] == 'openal-event-kill-enqueue' and x['stage'] == 1)
    early_kill[position:position] = finished
    check('kill_and_worker_return_before_enqueue_after_marker', early_kill, True)

    paired = ('openal-deinit', 'openal-deinit-array', 'openal-deinit-waitmix',
              'openal-deinit-events', 'openal-deinit-backend', 'openal-event-thread',
              'openal-event-stop', 'openal-event-kill-enqueue', 'openal-event-stop-post',
              'openal-event-join', 'openal-sem-init', 'openal-sem-destroy')
    for name in paired:
        for stage in (0, 1):
            changed = [x for x in baseline if not (x['operation'] == name and x['stage'] == stage)]
            check(name + '_missing_' + str(stage), changed, False)
        changed = copy.deepcopy(baseline)
        position = next(i for i, x in enumerate(changed) if x['operation'] == name)
        changed.insert(position, copy.deepcopy(changed[position]))
        check(name + '_duplicate_before', changed, False)

    for name in ('init', 'destroy', 'post', 'wait', 'trywait'):
        rows = symbolic_shutdown(trywait=(0, 123))
        primary = 'openal-sem-' + name
        for stage in (0, 1):
            check(name + '_missing_call_' + str(stage),
                  [x for x in rows if not (x['operation'] == primary and x['stage'] == stage)], False)
        check(name + '_missing_captured_errno',
              [x for x in rows if x['operation'] != primary + '-errno'], False)
        changed = copy.deepcopy(rows)
        next(x for x in changed if x['operation'] == primary + '-errno')['stage'] = 0
        check(name + '_malformed_errno_stage', changed, False)
        changed = copy.deepcopy(rows)
        next(x for x in changed if x['operation'] == primary and x['stage'] == 0)['code'] = 5
        check(name + '_malformed_before_code', changed, False)
        changed = copy.deepcopy(rows)
        next(x for x in changed if x['operation'] == primary and x['stage'] == 1)['code'] = -1
        next(x for x in changed if x['operation'] == primary + '-errno')['code'] = 5
        check(name + '_EIO_rejected', changed, False)

    changed = copy.deepcopy(baseline)
    returned = next(x for x in changed if x['operation'] == 'openal-event-thread' and x['stage'] == 1)
    changed.remove(returned)
    position = next(i for i, x in enumerate(changed)
                    if x['operation'] == 'openal-event-join' and x['stage'] == 1)
    changed.insert(position + 1, returned)
    check('worker_returns_after_join_return', changed, False)
    for location in ('before', 'after'):
        changed = copy.deepcopy(baseline)
        closed = next(x for x in changed if x['operation'] == 'java-audio-pcm-close')
        changed.remove(closed)
        position = next(i for i, x in enumerate(changed)
                        if x['operation'] == 'openal-deinit-backend'
                        and x['stage'] == (0 if location == 'before' else 1))
        changed.insert(position + (location == 'after'), closed)
        check('PCM_close_' + location + '_backend_join', changed, False)
    check('missing_kill_observation', [x for x in baseline if x['operation'] != 'openal-event-kill'], False)
    check('missing_PCM_close', [x for x in baseline if x['operation'] != 'java-audio-pcm-close'], False)
    for name in ('init', 'destroy', 'post', 'wait', 'trywait'):
        changed = symbolic_shutdown(trywait=(0, 123))
        error = next(x for x in changed if x['operation'] == 'openal-sem-' + name + '-errno')
        changed.remove(error)
        position = next(i for i, x in enumerate(changed)
                        if x['operation'] == 'openal-sem-' + name and x['stage'] == 1)
        changed.insert(position, error)
        check(name + '_errno_precedes_result', changed, False)
    changed = copy.deepcopy(baseline)
    next(x for x in changed if x['operation'] == 'openal-sem-wait' and x['stage'] == 1)['code'] = -1
    next(x for x in changed if x['operation'] == 'openal-sem-wait-errno')['code'] = 4
    check('final_EINTR_wait_has_no_successful_retry', changed, False)

    for row in inputs.values():
        assert binding(row['path']) == row, 'Input changed during symbolic checks'
    report = dict(schema=1, status='passed_low_level_openal_shutdown_grammar_reference',
                  appVersion='1.48', created=datetime.now(timezone.utc).isoformat(),
                  validator=validator_binding, helper='validate_openal_shutdown',
                  checks=len(cases), acceptedSymbolicCases=sum(x['result'] == 'accepted' for x in cases),
                  rejectedSymbolicCases=sum(x['result'] == 'rejected' for x in cases), cases=cases,
                  targetErrno=constants, inputs=list(inputs.values()),
                  completeHardwareReceiptConstructed=False, completeHardwareReceiptEvaluated=False,
                  hardwarePositiveAccepted=False, realFtpUsed=False, nativeExecuted=False,
                  consoleTested=False, nativePlay=False,
                  scope='Only the exact production shutdown helper is executed, against symbolic operation lists. '
                        'Accepted cases establish allowed scheduling and wrapper errno grammar; optional trywait '
                        'does not assert that the fixed tone fixture invokes trywait. '
                        'No native scheduling, audio, full trace/summary identity, or hardware success is established.')
    target = ROOT / 'artifacts/gpu-openal-shutdown-grammar-reference-1.48.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], checks=report['checks'], report=str(target))))


if __name__ == '__main__':
    main()
