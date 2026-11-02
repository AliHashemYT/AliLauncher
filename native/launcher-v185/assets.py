from pathlib import Path
import urllib.request,hashlib,json
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).parent;out=H/'assets';out.mkdir(exist_ok=True)
rows=[]
for name in ['Barlow-Medium.ttf','OFL.txt']:
 url='https://raw.githubusercontent.com/google/fonts/main/ofl/barlow/'+name
 p=out/name
 if not p.exists():
  with urllib.request.urlopen(url,timeout=30)as r:p.write_bytes(r.read())
 rows.append(dict(url=url,path=str(p.resolve()),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
data=bytearray();glyphs=[]
for size in [24,32,52]:
 font=ImageFont.truetype(str(out/'Barlow-Medium.ttf'),size);group=[]
 for i in range(32,127):
  c=chr(i);box=font.getbbox(c);w=max(1,box[2]-box[0]);h=max(1,box[3]-box[1]);im=Image.new('L',(w,h));ImageDraw.Draw(im).text((-box[0],-box[1]),c,font=font,fill=255)
  group.append((len(data),w,h,round(font.getlength(c)),box[0],box[1]));data.extend(im.tobytes())
 glyphs.append(group)
(out/'font.bin').write_bytes(data)
header='#pragma once\nstruct LcGlyph{unsigned offset;int w,h,advance,left,top;};\nstatic const unsigned LC_FONT_BYTES='+str(len(data))+';\nstatic const LcGlyph LC_GLYPHS[3][95]={\n'
for group in glyphs:header+='{'+','.join('{'+','.join(map(str,g))+'}'for g in group)+'},\n'
(H/'font.h').write_text(header+'};\n')
(out/'sources.json').write_text(json.dumps(dict(fontLicense='SIL OFL1.1',inputs=rows,bakedBytes=len(data)),indent=2)+'\n')
print('Baked',len(data),'bytes')
