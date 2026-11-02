# AliLauncher — created and maintained by AliHashemYT.
# Portable derivative of the original project-authored branding builder.
from pathlib import Path
import json,hashlib,shutil,math
from PIL import Image,ImageDraw,ImageFont
import qrcode
import argparse
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description='AliLauncher original/owner branding builder')
parser.add_argument('--source-dir',type=Path,default=ROOT/'native/launcher-v231')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();BASE=args.source_dir.resolve();HERE=args.output.resolve()
if HERE==BASE or BASE in HERE.parents:raise SystemExit('Choose an isolated output directory; frozen source is preserved')
assets=HERE/'assets';assets.mkdir(parents=True,exist_ok=True);(HERE/'core').mkdir(exist_ok=True)
shutil.copytree(BASE/'assets/fonts',assets/'fonts',dirs_exist_ok=True)
original=ROOT/'Icon.png';im=Image.open(original).convert('RGB')
for name,size in [('icon0.png',512),('creator.png',384),('cover-5.png',384)]:im.resize((size,size),Image.Resampling.LANCZOS).save(assets/name)
generated=BASE/'assets/emerald-isles-original.png'
if generated.exists():shutil.copyfile(generated,assets/'emerald-isles-original.png')
Image.open(assets/'emerald-isles-original.png').convert('RGB').resize((576,384),Image.Resampling.LANCZOS).save(assets/'cover-0.png')
scenes=[('Cyan Caverns',(11,25,42),(44,226,220)),('Sunset Valley',(54,29,51),(255,176,87)),('Snowbound',(29,46,71),(177,231,240)),('Amber Forge',(41,29,30),(249,161,76))]
for n,(name,sky,accent) in enumerate(scenes,1):
 a=Image.new('RGB',(576,384),sky);d=ImageDraw.Draw(a)
 for y in range(384):d.line((0,y,576,y),fill=tuple(int(v*(1-y/650)) for v in sky))
 d.rectangle((421,47,466,92),fill=accent)
 for depth in range(3):
  for x in range(-16,600,32):
   y=int(158+depth*49+math.sin(x*.018+n+depth)*28+math.cos(x*.04+n)*11)//16*16;c=tuple(int(v*(.28+depth*.16)) for v in accent);d.rectangle((x,y,x+31,384),fill=c);d.rectangle((x,y,x+31,y+9),fill=tuple(min(255,v+32) for v in c))
 x,y=270,139;side=67;d.polygon([(x,y),(x+side,y+35),(x,y+70),(x-side,y+35)],fill=accent);d.polygon([(x-side,y+35),(x,y+70),(x,y+144),(x-side,y+109)],fill=tuple(v//2 for v in accent));d.polygon([(x,y+70),(x+side,y+35),(x+side,y+109),(x,y+144)],fill=tuple(v*3//4 for v in accent))
 for j in range(n+1):d.rectangle((25+j*23,337,39+j*23,351),fill=accent)
 a.save(assets/f'cover-{n}.png')
qr=qrcode.QRCode(box_size=6,border=3,error_correction=qrcode.constants.ERROR_CORRECT_M);qr.add_data('https://www.youtube.com/@AliHashemYT');qr.make(fit=True);qr.make_image(fill_color='#091c22',back_color='white').save(assets/'creator-qr.png')
data=bytearray();glyphs=[];fontPath=assets/'fonts/Barlow-Medium.ttf'
for size in [18,24,36]:
 font=ImageFont.truetype(str(fontPath),size);table=[]
 for c in map(chr,range(32,127)):
  l,t,r,b=font.getbbox(c);w=max(1,r-l);h=max(1,b-t);mask=Image.new('L',(w,h));ImageDraw.Draw(mask).text((-l,-t),c,font=font,fill=255);table.append((len(data),w,h,round(font.getlength(c)),l,t));data.extend(mask.tobytes())
 glyphs.append(table)
(assets/'font.bin').write_bytes(data)
header='#pragma once\nstruct LcGlyph{unsigned offset;int w,h,advance,left,top;};\nstatic const unsigned LC_FONT_BYTES='+str(len(data))+';\nstatic const LcGlyph LC_GLYPHS[3][95]={\n'+',\n'.join('{'+','.join('{'+','.join(map(str,g))+'}' for g in table)+'}' for table in glyphs)+'\n};\n'
(HERE/'core/font.h').write_text(header,encoding='utf8')
(assets/'artwork-ledger.json').write_text(json.dumps({'brandOwner':'AliHashemYT','originalIcon':'Icon.png','iconOriginalSha256':hashlib.sha256(original.read_bytes()).hexdigest(),'iconDimensions':im.size,'channel':'https://www.youtube.com/@AliHashemYT','generatedCoverTool':'image_gen.imagegen','generatedCoverPrompt':'Original voxel emerald/cyan archipelago at dusk, waterfalls, lantern, crafting bench; no text, logos, known characters or advertising.','generatedCoverSource':'project-owned emerald-isles-original.png','builtins':'cover-1..4 are original code-authored voxel illustrations; cover-5 derives from supplied owner icon','thirdPartyCurseForgeAssets':False},indent=2),encoding='utf8')
print('Assets ready:',len(data),'font bytes; original icon',im.size)
