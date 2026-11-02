"""Emit the probe's original minimal SPIR-V 1.0 passthrough shaders.

No precompiled third-party shader or proprietary firmware bytes are used.
Outputs are checked structurally; target driver execution remains a hardware
gate. Instruction values follow Khronos' public SPIR-V specification.
"""
import argparse,json,struct,hashlib,subprocess
from pathlib import Path
def instruction(op,*values):return [(len(values)+1)<<16|op,*values]
def string(value):
    data=value.encode()+b'\0';data+=b'\0'*((-len(data))%4);return list(struct.unpack('<'+'I'*(len(data)//4),data))
def vertex():
    i=instruction;words=[0x07230203,0x00010000,0,24,0]
    words+=i(17,1)+i(14,0,1)+i(15,0,1,*string('main'),2,3,4,5)
    for target,location in ((2,0),(3,1),(4,0)):words+=i(71,target,30,location)
    words+=i(71,5,11,0)+i(19,6)+i(33,7,6)+i(22,8,32)+i(23,9,8,2)+i(23,10,8,3)+i(23,11,8,4)
    for ident,storage,value in ((12,1,9),(13,1,10),(14,3,10),(15,3,11)):words+=i(32,ident,storage,value)
    words+=i(43,8,16,0)+i(43,8,17,0x3f800000)
    for typ,ident,storage in ((12,2,1),(13,3,1),(14,4,3),(15,5,3)):words+=i(59,typ,ident,storage)
    words+=i(54,6,1,0,7)+i(248,18)+i(61,9,19,2)+i(61,10,20,3)
    words+=i(81,8,21,19,0)+i(81,8,22,19,1)+i(80,11,23,21,22,16,17)+i(62,5,23)+i(62,4,20)+i(253)+i(56)
    return words
def fragment():
    i=instruction;words=[0x07230203,0x00010000,0,18,0]
    words+=i(17,1)+i(14,0,1)+i(15,4,1,*string('main'),2,3)+i(16,1,7)
    words+=i(71,2,30,0)+i(71,3,30,0)+i(19,4)+i(33,5,4)+i(22,6,32)+i(23,7,6,3)+i(23,8,6,4)
    words+=i(32,9,1,7)+i(32,10,3,8)+i(43,6,11,0x3f800000)+i(59,9,2,1)+i(59,10,3,3)
    words+=i(54,4,1,0,5)+i(248,12)+i(61,7,13,2)
    for ident,index in ((14,0),(15,1),(16,2)):words+=i(81,6,ident,13,index)
    words+=i(80,8,17,14,15,16,11)+i(62,3,17)+i(253)+i(56);return words
def validate(words):
    if words[:2]!=[0x07230203,0x00010000] or words[4]!=0:raise ValueError('Wrong SPIR-V header')
    offset=5;counts={}
    while offset<len(words):
        size=words[offset]>>16;op=words[offset]&65535
        if size<1 or offset+size>len(words):raise ValueError('Malformed SPIR-V instruction')
        counts[op]=counts.get(op,0)+1;offset+=size
    if offset!=len(words) or counts.get(15)!=1 or counts.get(54)!=1 or counts.get(56)!=1 or counts.get(253)!=1:raise ValueError('Wrong SPIR-V function lifecycle')
    return counts
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--compiler',type=Path);args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    parts=['#pragma once','#include <stdint.h>'];rows=[]
    for name,words in [('vertex',vertex()),('fragment',fragment())]:
        binary=args.output/(name+'.spv')
        if args.compiler:
            source=args.output/('probe.'+('vert' if name=='vertex' else 'frag'))
            text='''#version 450
layout(location=0) in vec2 inputPosition;
layout(location=1) in vec3 inputColor;
layout(location=0) out vec3 color;
void main() {gl_Position=vec4(inputPosition,0.0,1.0);color=inputColor;}
''' if name=='vertex' else '''#version 450
layout(location=0) in vec3 color;
layout(location=0) out vec4 result;
void main() {result=vec4(color,1.0);}
'''
            source.write_text(text)
            command=[str(args.compiler),'-V','--target-env','vulkan1.0','--spirv-val',str(source),'-o',str(binary)]
            run=subprocess.run(command,capture_output=True,text=True,timeout=60)
            (args.output/(name+'-compile.log')).write_text(run.stdout+run.stderr)
            if run.returncode:raise ValueError('Khronos shader compilation/validation failed '+name)
            data=binary.read_bytes();words=list(struct.unpack('<'+'I'*(len(data)//4),data))
        else:data=struct.pack('<'+'I'*len(words),*words);binary.write_bytes(data)
        counts=validate(words)
        parts.append('static const uint32_t ps4java_gpu_'+name+'[] = {'+','.join(hex(w)+'U' for w in words)+'};')
        rows.append({'stage':name,'path':str(binary),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'instructions':sum(counts.values())})
    header=args.output/'probe_shaders.h';header.write_text('\n'.join(parts)+'\n');print(json.dumps({'shaders':rows,'header':str(header),'validation':'Khronos glslang Vulkan1.0 compilation with --spirv-val; no GPU execution' if args.compiler else 'structural only; no driver execution or SPIR-V conformance claim'}))
if __name__=='__main__':main()
