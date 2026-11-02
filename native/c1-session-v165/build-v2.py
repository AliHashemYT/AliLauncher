"""Replace the exact linked predecessor objects, whose recipe predates 1.63."""
from pathlib import Path
source=Path(__file__).with_name('build.py')
text=source.read_text(encoding='utf-8')
old="  assert link.count(oldobj)==1,(name,oldobj);link[link.index(oldobj)]=objects[name]['path']"
new="  matches=[value for value in link if Path(value).name==Path(oldobj).name];assert len(matches)==1,(name,matches);link[link.index(matches[0])]=objects[name]['path']"
assert text.count(old)==1;text=text.replace(old,new)
text=text.replace('c1-standalone-build-1.65-v1.json','c1-standalone-build-1.65-v2.json')
exec(compile(text,str(__file__),'exec'))
