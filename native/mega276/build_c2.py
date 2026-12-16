"""AliLauncher - created and maintained by AliHashemYT. 2.76: game-c2.bin with the launcher objects and the jar of front/.
usage: python build_c2.py"""
from older import recipe
r = recipe('build_games.py', [("load('game-c2-273.json'), load('frontend274.json'), load('frontend271.json')", "load('game-c2-273.json'), load('frontend276.json'), load('frontend271.json')"), ("b'Version 2.74\\0'", "b'Version 2.76\\0'"),
    # Other button texts: the compiler makes other copies of the string helpers of the C++ library and keeps ali_title apart.
    (r"|^\$|^\.L', n)", r"|^\$|^\.L|^_ZNSt3__1(4pair|pl)', n)"), ("'ali_notice', 'ali_qr', 'ALI_'", "'ali_notice', 'ali_qr', 'ali_title', 'ALI_'")])
out = r['output']('alilauncher-c2-276'); steps = []; row = r['java17'](out, steps); row['recipe'] = r['bind'](__file__); r['report']('game-c2-276.json', row); print('C2_276_BUILT')
