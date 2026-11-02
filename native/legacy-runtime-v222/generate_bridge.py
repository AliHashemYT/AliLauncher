"""Typed LWJGL2 facade -> parent-loaded LWJGL3; never substitute native ABIs.

Upstream constants/descriptors are read without initializing desktop native classes.
Unmapped entry points throw explicitly. The reference verifies the real client's
whole public GL/AL/BufferUtils call surface, not an invented capability mask.
"""
from pathlib import Path
import struct,zipfile,json,hashlib,subprocess,os,sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
class Class:
 def __init__(self,data):
  self.d=data;self.i=8;slots=self.u2();self.cp=[None]*slots;k=1
  while k<slots:
   tag=self.u1()
   if tag==1:n=self.u2();self.cp[k]=self.take(n).decode('utf-8',errors='replace')
   elif tag in (3,4):self.cp[k]=struct.unpack('>i'if tag==3 else'>f',self.take(4))[0]
   elif tag in (5,6):self.cp[k]=struct.unpack('>q'if tag==5 else'>d',self.take(8))[0];k+=1
   elif tag in (7,8,16,19,20):self.cp[k]=(tag,self.u2())
   elif tag in (9,10,11,12,17,18):self.cp[k]=(tag,self.u2(),self.u2())
   elif tag==15:self.cp[k]=(tag,self.u1(),self.u2())
   else:raise ValueError(tag)
   k+=1
  self.access=self.u2();self.name=self.cp[self.cp[self.u2()][1]];superclass=self.u2();self.super=self.cp[self.cp[superclass][1]]if superclass else None
  for _ in range(self.u2()):self.u2()
  self.fields=self.members();self.methods=self.members()
 def take(self,n):v=self.d[self.i:self.i+n];self.i+=n;return v
 def u1(self):return self.take(1)[0]
 def u2(self):return int.from_bytes(self.take(2),'big')
 def u4(self):return int.from_bytes(self.take(4),'big')
 def members(self):
  rows=[]
  for _ in range(self.u2()):
   a,n,d=self.u2(),self.cp[self.u2()],self.cp[self.u2()];attrs={}
   for _ in range(self.u2()):key=self.cp[self.u2()];attrs[key]=self.take(self.u4())
   rows.append((a,n,d,attrs))
  return rows
 def references(self):
  for row in self.cp:
   if isinstance(row,tuple)and row[0]in(10,11):
    _,c,nt=row;owner=self.cp[self.cp[c][1]];_,n,d=self.cp[nt];yield owner,self.cp[n],self.cp[d]
def typ(d,pos=0):
 c=d[pos];pos+=1
 if c=='[':name,pos=typ(d,pos);return name+'[]',pos
 if c=='L':end=d.index(';',pos);return d[pos:end].replace('/','.'),end+1
 return dict(V='void',Z='boolean',B='byte',C='char',S='short',I='int',J='long',F='float',D='double')[c],pos
def sig(d):
 a=[];p=1
 while d[p]!=')':t,p=typ(d,p);a.append(t)
 return typ(d,p+1)[0],a
def literal(value,desc):
 if isinstance(value,tuple)and value[0]==8:raise ValueError('Resolve String first')
 if desc=='Ljava/lang/String;':return json.dumps(value,ensure_ascii=True)
 if desc=='Z':return 'true'if value else'false'
 if desc=='C':return '(char)'+str(value)
 return str(value)+('L'if desc=='J'else'f'if desc=='F'else'd'if desc=='D'else'')
def main():
 legacy=Path(sys.argv[1]);modern=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=False)
 jars=list((legacy/'shared/libraries').rglob('*.jar'));twojar=next(p for p in jars if p.name=='lwjgl-2.9.4-nightly-20150209.jar');client=legacy/'shared/1.8.9/client.jar'
 two=zipfile.ZipFile(twojar);modernjars=list(modern.glob('lwjgl*.jar'));three={}
 for p in modernjars:
  with zipfile.ZipFile(p)as z:
   for n in z.namelist():
    if n.endswith('.class'):
     try:three[n[:-6]]=Class(z.read(n))
     except Exception as error:raise ValueError(str(p)+' / '+n)from error
 target_classes=[n[:-6]for n in two.namelist()if n.startswith(('org/lwjgl/opengl/','org/lwjgl/openal/'))and n.endswith('.class')and'$'not in n]
 target_classes=[n for n in target_classes if n in three and n not in ['org/lwjgl/opengl/GLContext','org/lwjgl/opengl/ContextCapabilities','org/lwjgl/opengl/Display','org/lwjgl/opengl/DisplayMode','org/lwjgl/opengl/PixelFormat','org/lwjgl/opengl/ContextAttribs','org/lwjgl/openal/AL','org/lwjgl/openal/ALC10','org/lwjgl/openal/ALC11','org/lwjgl/openal/ALCdevice','org/lwjgl/openal/ALCcontext']]
 target_classes+=['org/lwjgl/BufferUtils','org/lwjgl/opengl/ARBBufferObject']
 parents=out/'parent';children=out/'child';parents.mkdir();children.mkdir();mapping={};unsupported=[]
 aliases={'glGetInteger':'glGetIntegerv','glGetFloat':'glGetFloatv','glGetDouble':'glGetDoublev','glGetBoolean':'glGetBooleanv','glGetTexParameter':'glGetTexParameteriv','glGetTexLevelParameter':'glGetTexLevelParameteriv','glLight':'glLightfv','glMaterial':'glMaterialfv','glLightModel':'glLightModelfv','glFog':'glFogfv','glTexEnv':'glTexEnvfv','glTexGen':'glTexGenfv','glTexParameter':'glTexParameteriv','glLoadMatrix':'glLoadMatrixf','glMultMatrix':'glMultMatrixf','glGetQueryObject':'glGetQueryObjectiv','glGetQuery':'glGetQueryiv','glGetBufferParameter':'glGetBufferParameteriv','glGetShader':'glGetShaderiv','glGetProgram':'glGetProgramiv','glGetObjectParameterARB':'glGetObjectParameterivARB','glGetUniform':'glGetUniformfv','glUniform1':'glUniform1fv','glUniform2':'glUniform2fv','glUniform3':'glUniform3fv','glUniform4':'glUniform4fv','glUniformMatrix2':'glUniformMatrix2fv','glUniformMatrix3':'glUniformMatrix3fv','glUniformMatrix4':'glUniformMatrix4fv','alSource':'alSourcefv','alListener':'alListenerfv','alGetSource':'alGetSourcefv','alGetListener':'alGetListenerfv','alGetInteger':'alGetIntegerv','alGetFloat':'alGetFloatv','alGetDouble':'alGetDoublev','alGetBoolean':'alGetBooleanv'}
 def inherited(owner):
  if owner not in three:return{}
  c=three[owner];result=inherited(c.super);result.update({(n,d):a for a,n,d,_ in c.methods if a&1 and a&8});return result
 for owner in target_classes:
  c=Class(two.read(owner+'.class'));backend='Legacy'+owner.rsplit('/',1)[-1];simple=owner.rsplit('/',1)[-1];fields=[];fm=[];bm=[]
  methods=inherited(owner)
  for a,n,d,attrs in c.fields:
   if a&1 and a&8 and 'ConstantValue'in attrs:
    value=c.cp[int.from_bytes(attrs['ConstantValue'],'big')]
    if isinstance(value,tuple)and value[0]==8:value=c.cp[value[1]]
    fields.append('public static final '+typ(d)[0]+' '+n+'='+literal(value,d)+';')
  for a,n,d,_ in c.methods:
   if not(a&1 and a&8)or n.startswith('<'):continue
   ret,args=sig(d)
   # Java bridge classes never depend on LWJGL2-specific pointer/callback types.
   if any('org.lwjgl.'in t for t in [ret,*args]):continue
   params=','.join(t+' a'+str(i)for i,t in enumerate(args));values=','.join('a'+str(i)for i in range(len(args)))
   candidate=n if(n,d)in methods else aliases.get(n,n)
   if n=='alSourceStop'and 'IntBuffer'in d:candidate='alSourceStopv'
   if n.endswith('ARB')and(n,d)not in methods:
    stem=n[:-3]
    candidates=[stem+suffix+'ARB'for suffix in ['iv','fv','dv','bv']]
    candidate=next((x for x in candidates if(x,d)in methods),candidate)
   if (candidate,d)not in methods:
    # LWJGL2 used a shared name for float/int/double buffer overloads.
    for suffix in ['iv','fv','dv','bv','i','f','d']:
     tries=[candidate.replace('fv',suffix).replace('iv',suffix).replace('dv',suffix),n+suffix]
     found=next((x for x in tries if(x,d)in methods),None)
     if found:candidate=found;break
   callowner=owner
   promoted={'org/lwjgl/opengl/ARBVertexBufferObject':'org/lwjgl/opengl/GL15','org/lwjgl/opengl/ARBBufferObject':'org/lwjgl/opengl/GL15'}
   if (candidate,d)not in methods and owner in promoted and n.endswith('ARB')and(n[:-3],d)in inherited(promoted[owner]):callowner=promoted[owner];candidate=n[:-3]
   special=n in ['glShaderSource','glShaderSourceARB']and d=='(ILjava/nio/ByteBuffer;)V'
   ok=(candidate,d)in methods or callowner!=owner or special;mapping[(owner,n,d)]=ok
   body=('return 'if ret!='void'else'')+'org.ps4java.legacy.'+backend+'.'+n+'('+values+');'
   fm.append('public static '+ret+' '+n+'('+params+'){'+body+'}')
   if special:body=owner.replace('/','.')+'.'+n+'(a0,org.ps4java.legacy.LegacyBuffer.text(a1));'
   elif ok:body=('return 'if ret!='void'else'')+callowner.replace('/','.')+'.'+candidate+'('+values+');'
   else:
    body='throw new UnsupportedOperationException("Unported LWJGL2 entry: '+owner+'.'+n+d+'");';unsupported.append(dict(owner=owner,name=n,descriptor=d))
   bm.append('public static '+ret+' '+n+'('+params+'){'+body+'}')
  extends=' extends '+c.super.replace('/','.')if c.super in target_classes else''
  (children/(simple+'.java')).write_text('package '+owner.rsplit('/',1)[0].replace('/','.')+';\npublic class '+simple+extends+'{\n'+'\n'.join(fields+fm)+'\n}\n')
  (parents/(backend+'.java')).write_text('package org.ps4java.legacy;\npublic final class '+backend+'{\n'+'\n'.join(bm)+'\n}\n')
 # Capability booleans are queried from the genuine current GL3 context.
 caps=Class(two.read('org/lwjgl/opengl/ContextCapabilities.class'));fields=[n for a,n,d,_ in caps.fields if a&1 and d=='Z']
 (children/'ContextCapabilities.java').write_text('package org.lwjgl.opengl;\npublic final class ContextCapabilities{\n'+''.join('public final boolean '+n+'=org.ps4java.legacy.LegacyContext.flag("'+n+'");\n'for n in fields)+'}\n')
 (children/'GLContext.java').write_text('package org.lwjgl.opengl;\npublic final class GLContext{private static final ThreadLocal<ContextCapabilities>C=new ThreadLocal<>();public static ContextCapabilities getCapabilities(){ContextCapabilities c=C.get();if(c==null){c=new ContextCapabilities();C.set(c);}return c;}public static void useContext(Object c)throws org.lwjgl.LWJGLException{if(c==null)C.remove();else org.ps4java.legacy.LegacyContext.current();}public static void useContext(Object c,boolean forward)throws org.lwjgl.LWJGLException{useContext(c);}}\n')
 (parents/'LegacyContext.java').write_text('package org.ps4java.legacy;\npublic final class LegacyContext{public static void current(){org.lwjgl.opengl.GL.getCapabilities();}public static boolean flag(String n){Object c=org.lwjgl.opengl.GL.getCapabilities();try{return c.getClass().getField(n).getBoolean(c);}catch(NoSuchFieldException e){return false;}catch(IllegalAccessException e){throw new IllegalStateException(e);}}}\n')
 (parents/'LegacyBuffer.java').write_text('package org.ps4java.legacy;\npublic final class LegacyBuffer{public static String text(java.nio.ByteBuffer b){java.nio.ByteBuffer c=b.duplicate();int end=c.position();while(end<c.limit()&&c.get(end)!=0)end++;c.limit(end);return java.nio.charset.StandardCharsets.UTF_8.decode(c).toString();}}\n')
 used=set()
 for jar in [client,*jars]:
  with zipfile.ZipFile(jar)as z:
   for name in z.namelist():
    if not name.endswith('.class')or name.startswith(('org/lwjgl/','net/java/')):continue
    try:c=Class(z.read(name))
    except Exception:continue
    used.update(ref for ref in c.references()if ref[0]in target_classes)
 def mapped(o,n,d):
  if (o,n,d)in mapping:return mapping[(o,n,d)]
  if o+'.class'in two.namelist():
   parent=Class(two.read(o+'.class')).super
   if parent in target_classes:return mapped(parent,n,d)
  return False
 missing=[dict(owner=o,name=n,descriptor=d)for o,n,d in sorted(used)if not mapped(o,n,d)]
 receipt=dict(schema=1,status='generated_typed_GL_AL_facade_with_explicit_unsupported_entries',upstreamLwjgl2=bind(twojar),officialClient=bind(client),parentJars=[bind(p)for p in modernjars],generatedSources=[bind(p)for folder in [parents,children]for p in folder.glob('*.java')],mappedMethods=sum(mapping.values()),explicitUnsupportedMethods=len(unsupported),referencedMethods=len(used),unmappedReferencedMethods=missing,outputDirectory=str(out),physicalPS4Verified=False)
 (out/'generation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(output=str(out),mapped=receipt['mappedMethods'],unsupportedReferenced=missing),indent=2))
if __name__=='__main__':main()
