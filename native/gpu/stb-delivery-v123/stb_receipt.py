"""Strict STB sub-result and trace grammar for GPU1.23; no network or receipts.

This module checks only the new STB region. The caller must retain the full
package/run identity, native GPU, Java GPU, OpenAL and JVM lifecycle gates.
"""

import re

STB_OPS = frozenset(('java-stb-invoke', 'java-stb-phase', 'java-stb-returned'))
STB_BOOLS = frozenset(('registered', 'returned', 'localFramePushed',
                       'localFramePopped', 'nativeRendererChecked', 'guards'))
STB_INTS = frozenset(('code', 'phase', 'result', 'frames', 'pngAllocations',
                     'pngFrees', 'packBegins', 'packEnds', 'atlasNonzero',
                     'atlasPartial', 'glyphs', 'checks', 'submitted',
                     'acknowledged', 'opened', 'closed', 'handle', 'errors',
                     'lastPending'))
STB_STRINGS = frozenset(('atlasSha256', 'canvasSha256', 'renderer'))
PNG_PIXELS = (255, 0, 0, 255, 0, 255, 0, 255,
              0, 0, 255, 255, 255, 255, 255, 255)
FONT_PIXELS = (10, 22, 36, 255, 80, 255, 190, 255,
               80, 255, 190, 255, 255, 0, 0, 255)
GNM_CALLS = ('sceGnmFlushGarlic', 'sceGnmSubmitCommandBuffers')


def _require(value, message):
    if not value:
        raise ValueError(message)


def _integer(value, low=-(2**31), high=2**31-1):
    return type(value) is int and low <= value <= high


def _stb_fields(value):
    _require(type(value) is dict and
             set(value) == STB_BOOLS | STB_INTS | STB_STRINGS | {'pixels'},
             'STB summary fields')
    for key in STB_BOOLS:
        _require(type(value[key]) is bool, 'STB boolean type: ' + key)
    for key in STB_INTS:
        _require(_integer(value[key]), 'STB integer type/bounds: ' + key)
    for key in STB_STRINGS:
        _require(type(value[key]) is str, 'STB string type: ' + key)
    for key in ('atlasSha256', 'canvasSha256'):
        _require(value[key] == '' or re.fullmatch('[0-9a-f]{64}', value[key]) is not None,
                 'STB SHA-256 format: ' + key)
    _require(len(value['renderer']) <= 256 and
             all(32 <= ord(c) < 127 for c in value['renderer']),
             'STB renderer text/bounds')
    pixels = value['pixels']
    _require(type(pixels) is list and len(pixels) == 2 and
             all(type(frame) is list and len(frame) == 16 and
                 all(_integer(c, 0, 255) for c in frame) for frame in pixels),
             'STB pixel geometry/type')
    return value


def stb_summary(row):
    """Parse the optional joined-worker result, preserving valid failure reports."""
    _require(type(row) is dict and type(row.get('workerJoined')) is bool,
             'STB outer joined type')
    if not row['workerJoined']:
        _require('javaStb' not in row, 'Unjoined STB result claim')
        return None
    _require('javaStb' in row, 'Missing STB summary')
    return _stb_fields(row['javaStb'])

def exception_summary(row):
    if not row['workerJoined']:
        _require('javaStbException' not in row,'Unjoined STB exception claim');return
    value=row.get('javaStbException')
    _require(type(value) is dict and set(value)=={'type','hint','cleared'},'STB exception fields')
    _require(type(value['type']) is str and len(value['type'])<128 and
             (value['type']=='' or re.fullmatch('[A-Za-z0-9_.$]+',value['type']) is not None),'STB exception type')
    _require(_integer(value['hint'],0,9) and type(value['cleared']) is bool,'STB exception hint/cleared')
    _require(value['cleared'] or (value['type']=='' and value['hint']==0),'Uncleared STB exception data')


def stb_verified(value):
    """Return whether a strictly typed STB sub-result satisfies its success gate."""
    try:
        value = _stb_fields(value)
    except (TypeError, ValueError):
        return False
    renderer = value['renderer']
    return (all(value[k] is True for k in STB_BOOLS) and
            value['code'] == value['errors'] == value['lastPending'] == 0 and
            value['phase'] == 4 and value['result'] == 511 and value['frames'] == 2 and
            value['pngAllocations'] == value['pngFrees'] ==
            value['packBegins'] == value['packEnds'] == 1 and
            value['glyphs'] == 95 and value['checks'] >= 200 and
            100 < value['atlasPartial'] < value['atlasNonzero'] < 512*512 and
            value['atlasNonzero'] > 1000 and
            value['submitted'] == value['acknowledged'] == 3 and
            value['opened'] == value['closed'] and value['opened'] in (1, 2) and
            value['handle'] == -1 and
            value['pixels'] == [list(PNG_PIXELS), list(FONT_PIXELS)] and
            all(re.fullmatch('[0-9a-f]{64}', value[k]) is not None
                for k in ('atlasSha256', 'canvasSha256')) and
            renderer.startswith('zink Vulkan ') and 'Liverpool' in renderer and
            'MESA_RADV' in renderer and
            not any(name in renderer.lower() for name in
                    ('softpipe', 'llvmpipe', 'lavapipe', 'swiftshader', 'software')))


def _trace_rows(operations):
    _require(type(operations) is list and 1 <= len(operations) <= 16384,
             'STB trace list/bounds')
    for row in operations:
        _require(type(row) is dict, 'STB trace row object')
        if set(row) == {'javaStage'}:
            _require(type(row['javaStage']) is str and
                     0 < len(row['javaStage']) <= 256 and
                     all(32 <= ord(c) < 127 for c in row['javaStage']),
                     'STB Java-stage text')
            continue
        _require(set(row) == {'operation', 'stage', 'code'} and
                 type(row['operation']) is str and
                 _integer(row['stage'], 0, 6) and _integer(row['code']),
                 'STB operation row fields/types')
        if row['operation'].startswith('java-stb-'):
            _require(row['operation'] in STB_OPS, 'Unknown STB operation')


def _unique(operations, key, value):
    matches = [i for i, row in enumerate(operations) if row.get(key) == value]
    _require(len(matches) == 1, 'STB missing/repeated boundary: ' + value)
    return matches[0]


def _gnm(segment):
    first_returns = []
    for name in GNM_CALLS:
        calls = [(i, row) for i, row in enumerate(segment) if row.get('operation') in
                 ('before-' + name, 'after-' + name)]
        _require(calls and len(calls) % 2 == 0, 'STB missing GNM pair: ' + name)
        for before, after in zip(calls[::2], calls[1::2]):
            _require(before[1]['operation'] == 'before-' + name and
                     after[1]['operation'] == 'after-' + name and
                     before[1]['code'] == after[1]['code'] == 0 and
                     before[1]['stage'] == after[1]['stage'],
                     'STB failed/reordered GNM call: ' + name)
        first_returns.append(calls[1][0])
    return first_returns


def _video_ownership(region):
    active = registered = failed = pending = False
    flips = 0
    for row in region:
        name = row.get('operation')
        if name == 'window-video-open':
            _require(not active and not pending and flips == 0,
                     'STB video open while owned or after frames')
            active = True
        elif name == 'window-video-register':
            _require(active and not registered and not failed and flips == 0,
                     'STB video registration ownership')
            registered, failed = row['code'] == 0, row['code'] < 0
        elif name == 'window-video-submit':
            _require(active and registered and not pending and not failed,
                     'STB video submit ownership')
            pending = True
        elif name == 'window-video-acknowledged':
            _require(active and registered and pending,
                     'STB video acknowledgement ownership')
            pending = False
            flips += 1
        elif name == 'window-video-close':
            _require(active and not pending and
                     (failed and flips == 0 or registered and flips == 3),
                     'STB video close while unowned or unfinished')
            active = registered = failed = False
    _require(not active and not pending and flips == 3,
             'STB video ownership not fully closed')


def validate_stb_trace(operations, *, opened, closed):
    """Validate the bounded STB grammar, not a complete hardware receipt.

    The low-level test suite can exercise this grammar without constructing an
    identity-bearing hardware receipt or asserting that synthetic events ran.
    """
    _trace_rows(operations)
    _require(_integer(opened, 1, 2) and _integer(closed, 1, 2) and opened == closed,
             'STB trace port counts')
    start = _unique(operations, 'operation', 'java-stb-invoke')
    end = _unique(operations, 'operation', 'java-stb-returned')
    prior = _unique(operations, 'operation', 'java-glfw-window-returned')
    audio = _unique(operations, 'operation', 'java-audio-invoke')
    destroy = _unique(operations, 'javaStage', 'Zero DestroyJavaVM begin')
    _require(prior < start < end < audio < destroy, 'STB runtime ownership order')
    _require(operations[start]['stage'] == 0 and operations[end]['stage'] == 4 and
             operations[start]['code'] == operations[end]['code'] == 0,
             'STB invocation/return value')
    positions = [i for i, row in enumerate(operations)
                 if row.get('operation') == 'java-stb-phase']
    _require(len(positions) == 5 and start < positions[0] and positions[-1] < end and
             [operations[i]['stage'] for i in positions] == list(range(5)) and
             all(operations[i]['code'] == 0 for i in positions),
             'STB phase sequence/value')
    begin, finish = positions[0], positions[-1]
    region = operations[begin+1:finish]
    _require(not any(row.get('operation') == 'window-glfw-error' for row in region),
             'STB GLFW error')

    # All three actual flips (initial clear plus decoded image plus font UI)
    # must live in their own phase interval, not be borrowed from older windows.
    for a, b in zip(positions[:3], positions[1:4]):
        segment = operations[a+1:b]
        gnm_returns = _gnm(segment)
        submit = [i for i, row in enumerate(segment)
                  if row.get('operation') == 'window-video-submit']
        ack = [i for i, row in enumerate(segment)
               if row.get('operation') == 'window-video-acknowledged']
        _require(len(submit) == len(ack) == 1 and submit[0] < ack[0] and
                 segment[submit[0]]['code'] == segment[ack[0]]['code'] == 0 and
                 segment[submit[0]]['stage'] == segment[ack[0]]['stage'] == 0,
                 'STB phase lacks exact native submit/ack')
        _require(all(position < submit[0] for position in gnm_returns),
                 'STB native GNM forwarding happened after presentation')
    for name in ('window-video-submit', 'window-video-acknowledged'):
        matches = [row for row in region if row.get('operation') == name]
        _require(len(matches) == 3 and all(row['code'] == 0 for row in matches),
                 'STB three-flip count/success')

    # Native hooks publish each open as a raw-call/return/observer triple.
    opens = [row for row in region if row.get('operation') in
             ('window-video-before-open', 'window-video-open-returned', 'window-video-open')]
    _require(len(opens) == opened*3, 'STB native open triple count')
    for offset in range(0, len(opens), 3):
        before, returned, observed = opens[offset:offset+3]
        _require([x['operation'] for x in (before, returned, observed)] ==
                 ['window-video-before-open', 'window-video-open-returned', 'window-video-open'] and
                 before['stage'] == returned['stage'] == observed['stage'] == 0 and
                 before['code'] == 0 and returned['code'] == observed['code'] and
                 returned['code'] >= 0, 'STB native open triple order/value')
    closing = [i for i in range(begin+1, finish)
               if operations[i].get('operation') == 'window-video-close']
    _require(len(closing) == closed and all(operations[i]['code'] == 0 and
             operations[i]['stage'] == 0 for i in closing), 'STB native close count/value')
    _require(positions[3] < closing[-1] < finish, 'STB final close before cleanup phase')
    registrations = [row for row in region if row.get('operation') == 'window-video-register']
    _require(len(registrations) == opened and
             sum(row['code'] == 0 for row in registrations) == 1 and
             sum(row['code'] < 0 for row in registrations) == opened-1 and
             all(row['stage'] == 0 for row in registrations),
             'STB VideoOut registration outcome/count')
    initial = operations[begin+1:positions[1]]
    _require(sum(row.get('operation') == 'window-video-open' for row in initial) == opened and
             sum(row.get('operation') == 'window-video-register' for row in initial) == opened,
             'STB native ports opened/registered after initial phase')
    _require(not any(row.get('operation', '').startswith('window-video-')
                     for row in operations[start:begin]+operations[finish:end+1]),
             'STB video events outside ownership phases')
    _video_ownership(region)


def validate_stb_success(row, operations):
    """Apply STB success gates after the caller's complete receipt validation."""
    value = stb_summary(row)
    _require(value is not None and stb_verified(value), 'STB worker did not complete')
    exception_summary(row)
    _require(row['javaStbException']==dict(type='',hint=0,cleared=False),'STB session had a Java exception')
    _require(type(row.get('renderer')) is str and value['renderer'] == row['renderer'],
             'STB/native renderer identity mismatch')
    validate_stb_trace(operations, opened=value['opened'], closed=value['closed'])
