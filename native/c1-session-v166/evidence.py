"""Strict C1 success predicate: missing, malformed or bool-as-int fails closed."""
def integer(value):return type(value) is int
def exact_int(value,expected):return integer(value) and value==expected
def compiled_method_verified(cache,actual,timing):
    if not all(type(x) is dict for x in (cache,actual,timing)):return False
    if not all(exact_int(cache.get(n),0) for n in ['code','protectCode','restoreCode','releaseCode']):return False
    if not exact_int(cache.get('bytes'),16*1024*1024):return False
    for name,expected in [('queryCodes',0),('observedModes',7)]:
        value=cache.get(name)
        if type(value) is not list or len(value)!=2 or not all(exact_int(x,expected) for x in value):return False
    if cache.get('canaries') is not True or cache.get('containsQueriedPages') is not True or cache.get('javaHeapExecutable') is not False:return False
    if actual.get('probe')!='actual_HotSpot_C1_Java_method' or not exact_int(actual.get('code'),0) or not exact_int(actual.get('result'),7) or actual.get('exception') is not False:return False
    expected=dict(nativeMethodStatus=31,checks=144,iterations=131072,repetitions=2,checksum=-42015391744)
    if timing.get('probe')!='C1_integer_timing' or not all(exact_int(timing.get(k),v) for k,v in expected.items()):return False
    return integer(timing.get('elapsedNs')) and 0<timing['elapsedNs']<180_000_000_000
