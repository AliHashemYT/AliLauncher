from pathlib import Path
HERE=Path(__file__).resolve().parent;p=HERE/'test-world-reload-v2.py';assert not p.exists()
t=(HERE/'test-world-reload.py').read_text().replace('minecraft-world-reload-v1','minecraft-world-reload-v2').replace('java-minecraft-world-image-v1','java-minecraft-world-image-v3')
a="c[1:1]=[*exports,'-javaagent:'+str(agent)+'='+str(names)]";assert t.count(a)==1
t=t.replace(a,"c[1:1]=[*exports,'-Dps4java.imageio.unavailable=true','-javaagent:'+str(agent)+'='+str(names)]")
p.write_text(t);print(str(p))
