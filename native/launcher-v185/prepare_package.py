from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).parent;R=H.parents[1]
t=(R/'native/minecraft-c1-v183/package_builder.py').read_text().replace('1.83','1.85').replace('v183','v185')
t=t.replace('minecraft-c1-package-1.85-v1.json','native-launcher-package-1.85-v1.json').replace('minecraft-c1-build-1.85-v2.json','native-launcher-build-1.85-v3.json').replace('minecraft-c1-reference-1.85-v1.json','native-launcher-reference-1.85-v2.json').replace('native-orbiscraft-1.85.md','native-launcher-1.85.md')
t=t.replace('D:/PS4-Java-Builds/minecraft-c1-package-1.85','H:/PS4-Java-Builds/native-launcher-package-1.85')
t=t.replace('IV0000-PSJV00003_00-PS4JAVAGPU000000','IV0000-PSJV00004_00-ORBISCRAFT000000').replace("sfo_values['TITLE_ID']=='PSJV00003'","sfo_values['TITLE_ID']=='PSJV00004'").replace('OrbisCraft Minecraft JIT','OrbisCraft Launcher')
needle=" # This is the new output copy; the prior SFO stays immutable."
insert=""" run([tool,'sfo_setentry',sfo,'TITLE_ID','--type','Utf8','--maxsize','12','--value','PSJV00004'],'sfo-launcher-title-id')
 run([tool,'sfo_setentry',sfo,'CONTENT_ID','--type','Utf8','--maxsize','48','--value',content],'sfo-launcher-content-id')
"""
assert needle in t;t=t.replace(needle,insert+needle)
start=t.index("purpose='");end=t.index("',sourceSession=",start)
t=t[:start]+"purpose='Native controller frontend, isolated instance create/clone/rename/trash/RAM, selected-instance gameDir and one-use fresh-process launcher-game handoff. Physical1.83 C1/GPU/audio/LAN engine retained. Default new instance1536MiB; copied baseline2048MiB. Online catalog/Fabric templates locked pending actual Orbis integration. Official demo only. No183/184 source or save overwrite. Self-exec and controller UI are physical-test pending."+t[end:]
needle=" shutil.copyfile(sourceReport,stage/'sources/c1-development/linked-session.json')"
extra=['native-launcher-candidates-1.85-v1.json','minecraft-c1-1.83-outcome-v1.json','minecraft-c1-1.83-preserved-v1.json']
t=t.replace(needle," for name in "+repr(extra)+":shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)\n shutil.copytree(HERE/'assets',stage/'launcher')\n shutil.copyfile(HERE/'assets/icon0.png',stage/'sce_sys/icon0.png')\n"+needle)
(H/'package_builder.py').write_text(t)
(H/'run_package.py').write_text((R/'native/minecraft-c1-v183/run_package.py').read_text())
im=Image.new('RGB',(512,512),'#10151f');d=ImageDraw.Draw(im);font=str(H/'assets/Barlow-Medium.ttf')
d.rounded_rectangle((52,52,460,460),56,fill='#192b34');d.rounded_rectangle((166,110,346,290),38,fill='#78edbc')
d.text((205,103),'O',font=ImageFont.truetype(font,150),fill='#142d2b')
d.text((72,325),'ORBISCRAFT',font=ImageFont.truetype(font,60),fill='#edf3fb');d.text((160,399),'LAUNCHER',font=ImageFont.truetype(font,34),fill='#96a7bd')
im.save(H/'assets/icon0.png')
