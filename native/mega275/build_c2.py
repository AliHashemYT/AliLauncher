"""AliLauncher - created and maintained by AliHashemYT. 2.75: game-c2.bin with the launcher objects and the jar of front/.
usage: python build_c2.py"""
from older import recipe
r = recipe('build_games.py', [("load('game-c2-273.json'), load('frontend274.json'), load('frontend271.json')", "load('game-c2-273.json'), load('frontend275.json'), load('frontend271.json')"), ("b'Version 2.74\\0'", "b'Version 2.75\\0'")])
out = r['output']('alilauncher-c2-275'); steps = []; row = r['java17'](out, steps); row['recipe'] = r['bind'](__file__); r['report']('game-c2-275.json', row); print('C2_275_BUILT')
