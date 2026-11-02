from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
old=ROOT/'native/c1-session-v165'
for name in ['collect.py','collect-v2.py','evidence.py']:
 target=HERE/name;assert not target.exists();text=(old/name).read_text(encoding='utf-8').replace('1.65','1.66').replace('v165','v166');target.write_text(text,encoding='utf-8')
print('Prepared bounded 1.66 receiver with unchanged strict compiled-method predicate')
