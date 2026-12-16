"""AliLauncher - created and maintained by AliHashemYT. 2.75: game25.bin and game263.bin, the 2.74 ones with the repaired Java 25
image (image/build_image.py). usage: python build_java25.py"""
import sys
from older import recipe
r = recipe('build_games.py', [("load('desktop274.json')", "load('desktop275.json')"), ("'v274-', base['buildId'])", "'v275-', base['buildId'])"), ("assert 'v274' in identity", "assert 'v275' in identity"),
                              ("    driver(link, 'vulkan')\n", "")])
bind, output, report, command, load = (r[n] for n in ('bind', 'output', 'report', 'command', 'load'))


def main():
    out = output('alilauncher-java25-275'); print(out, flush=True)
    for name, receipt, labels in (('game25', 'game25-274.json', (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o'))),
                                  ('game263', 'minecraft263-game274.json', (('compile-game-main', 'game-main.o'), ('compile-game-graphics', 'game-graphics.o')))):
        steps = []; new = load('driver274.json')['archives']['vulkan']['new']['path']; link = command(load(receipt)['commands'], 'link-' + name); assert link.count(new) == 1
        row = r['java25'](out, name, receipt, link, labels, steps); row['recipe'] = bind(__file__); report(receipt.replace('274', '275'), row)
    print('JAVA25_275_BUILT')


if __name__ == '__main__': main()
