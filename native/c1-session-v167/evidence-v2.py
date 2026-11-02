"""Require final v8 generational-GC and TLS evidence in the strict 1.67 rules.

The preserved v1 predicate supplies the lifecycle, ordered-stage, compiled-code,
timing and parser contracts. This additive revision never accepts a v7-shaped
result as proof of the strengthened v8 checks.
"""
from pathlib import Path

_source=Path(__file__).with_name('evidence.py')
_text=_source.read_text(encoding='utf-8')
_marker='    compiled=header_ok and not errors\n'
_extra='''    # v8 requires TLS coherence throughout the JNI-backed workload, not merely
    # a count of environments observed on three threads.
    for index,name in enumerate(PHASES):
        rows=[x for x in selected if x.get('probe')=='C1_expanded_phase' and x.get('event')=='result' and exact_int(x.get('index'),index)]
        need(len(rows)==1 and exact_int(rows[0].get('nativeThreadIdentityErrors'),0),'phase '+name+' JNI thread/TLS identity mismatch or missing evidence')
    need(exact_int(final.get('nativeThreadIdentityErrors'),0),'final JNI thread/TLS identity error counter missing or nonzero')
    # A full collection can rescue an old-to-young store even with a missing
    # remembered-set update. Require no full GC during the bounded pressure.
    fb,fa=barrier.get('fullBefore'),barrier.get('fullAfter')
    need(natural(fb) and natural(fa) and fa==fb,'full GC occurred during minor-GC barrier pressure, or counters missing')
'''
assert _text.count(_marker)==1
exec(compile(_text.replace(_marker,_extra+_marker),str(_source),'exec'))
