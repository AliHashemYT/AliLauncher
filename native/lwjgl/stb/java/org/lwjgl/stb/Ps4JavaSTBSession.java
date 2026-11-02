package org.lwjgl.stb;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import java.util.Base64;
import org.lwjgl.system.Library;
import static org.lwjgl.stb.STBImage.*;
import static org.lwjgl.stb.STBImageWrite.*;
import static org.lwjgl.stb.STBImageResize.*;
import static org.lwjgl.stb.STBRectPack.*;
import static org.lwjgl.stb.STBTruetype.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Genuine generated STB JNI calls, bounded image data, and explicit cleanup. */
public final class Ps4JavaSTBSession {
    private static final String PNG="iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR4nGP4z8DwHwyBNBgAAEnICff5q7YNAAAAAElFTkSuQmCC";
    private static final int[] PIXELS={255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255};
    private static final int CANARY=0x2ea74d91;
    private static int checks;
    private static void require(boolean value,String what){if(!value)throw new AssertionError(what);++checks;}
    private static IntBuffer guard(){IntBuffer value=memAllocInt(3);value.put(0,CANARY).put(1,-7).put(2,CANARY);return value;}
    private static IntBuffer slot(IntBuffer value){value.position(1).limit(2);return value.slice();}
    private static void canary(IntBuffer value){value.clear();require(value.get(0)==CANARY&&value.get(2)==CANARY,"STB output bounds");}
    private static void pixels(ByteBuffer image,int channels){
        require(image!=null&&image.remaining()==4*channels,"STB decoded capacity");
        for(int p=0;p<4;++p)for(int c=0;c<channels;++c)require((image.get(p*channels+c)&255)==PIXELS[p*4+c],"STB exact pixels");
    }
    private static int worker(String jar)throws Exception {
        File parent=new File(jar).getParentFile();
        require("Orbis".equals(System.getProperty("os.name"))&&"amd64".equals(System.getProperty("os.arch")),"STB platform");
        require(Ps4JavaSTBSession.class.getClassLoader()==ClassLoader.getSystemClassLoader()&&
            Ps4JavaSTBSession.class.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"STB probe origin");
        require(STBImage.class.getClassLoader()==ClassLoader.getSystemClassLoader()&&
            STBImage.class.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(parent,"lwjgl-orbis-stb-3.3.1.jar").toURI()),"STB API origin");
        require(Library.class.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(parent,"lwjgl-orbis-core-3.3.1.jar").toURI()),"STB core origin");
        ByteBuffer source=null,rgba=null,rgb=null,roundtrip=null,resized=null,invalid=null,font=null;
        IntBuffer gx=null,gy=null,gc=null;STBIWriteCallback callback=null;
        STBRPContext context=null;STBRPNode.Buffer nodes=null;STBRPRect.Buffer rects=null;
        int mask=0;
        try {
            byte[] png=Base64.getDecoder().decode(PNG);source=memAlloc(png.length);source.put(png).flip();
            if(Boolean.getBoolean("ps4java.stb.corruptFixture"))source.put(0,(byte)0);
            gx=guard();gy=guard();gc=guard();
            require(stbi_info_from_memory(source,slot(gx),slot(gy),slot(gc)),"STB PNG metadata");
            require(gx.get(1)==2&&gy.get(1)==2&&gc.get(1)==4&&!stbi_is_16_bit_from_memory(source),"STB PNG shape");
            canary(gx);canary(gy);canary(gc);mask|=1;
            rgba=stbi_load_from_memory(source,slot(gx),slot(gy),slot(gc),4);pixels(rgba,4);
            canary(gx);canary(gy);canary(gc);mask|=2;
            rgb=stbi_load_from_memory(source,slot(gx),slot(gy),slot(gc),3);pixels(rgb,3);
            require(gc.get(1)==4,"STB original channel count");canary(gx);canary(gy);canary(gc);mask|=4;
            ByteArrayOutputStream bytes=new ByteArrayOutputStream();int[] writes={0};
            callback=STBIWriteCallback.create((ignored,data,length)->{
                if(length<0||length>131072||bytes.size()+length>131072)throw new AssertionError("STB bounded encode callback");
                ByteBuffer chunk=memByteBuffer(data,length);byte[] copy=new byte[length];chunk.get(copy);bytes.write(copy,0,copy.length);++writes[0];
            });
            require(stbi_write_png_to_func(callback,0,2,2,4,rgba,8)&&writes[0]>0,"STB PNG native writer callback");
            byte[] encoded=bytes.toByteArray();require(encoded.length>32&&encoded.length<131072,"STB encoded PNG bounds");
            roundtrip=memAlloc(encoded.length);roundtrip.put(encoded).flip();
            ByteBuffer decoded=stbi_load_from_memory(roundtrip,slot(gx),slot(gy),slot(gc),4);
            try{pixels(decoded,4);}finally{if(decoded!=null)stbi_image_free(decoded);}
            canary(gx);canary(gy);canary(gc);mask|=8;
            invalid=memCalloc(32);
            require(stbi_load_from_memory(invalid,slot(gx),slot(gy),slot(gc),4)==null,"STB malformed image rejected");
            require(stbi_failure_reason()!=null,"STB native error reason available");
            for(int length:new int[]{8,16,24,33}){
                source.limit(length);ByteBuffer broken=stbi_load_from_memory(source,slot(gx),slot(gy),slot(gc),4);
                try{require(broken==null,"STB truncated PNG rejected");}finally{if(broken!=null)stbi_image_free(broken);}
                canary(gx);canary(gy);canary(gc);
            }
            source.clear();mask|=16;
            resized=memAlloc(20);for(int i=0;i<20;++i)resized.put(i,(byte)0x6d);
            resized.position(2).limit(18);ByteBuffer output=resized.slice();
            invalid.clear();invalid.put(0,(byte)16).put(1,(byte)32).put(2,(byte)64).put(3,(byte)255);invalid.limit(4);
            require(stbir_resize_uint8(invalid,1,1,4,output,2,2,8,4),"STB native image resize");
            int[] solid={16,32,64,255};for(int p=0;p<4;++p)for(int c=0;c<4;++c)require((output.get(p*4+c)&255)==solid[c],"STB constant-color resize pixels");
            resized.clear();require(resized.get(0)==0x6d&&resized.get(1)==0x6d&&resized.get(18)==0x6d&&resized.get(19)==0x6d,"STB resized bounds");mask|=32;
            context=STBRPContext.calloc();nodes=STBRPNode.calloc(4);rects=STBRPRect.calloc(4);
            for(int i=0;i<4;++i)rects.get(i).id(i).w(2).h(2);
            stbrp_init_target(context,4,4,nodes);require(stbrp_pack_rects(context,rects)==1,"STB native rectangle packing");
            for(int i=0;i<4;++i){STBRPRect r=rects.get(i);require(r.was_packed()&&r.x()>=0&&r.y()>=0&&r.x()+2<=4&&r.y()+2<=4,"STB rectangle extent");
                for(int j=0;j<i;++j){STBRPRect q=rects.get(j);require(r.x()+2<=q.x()||q.x()+2<=r.x()||r.y()+2<=q.y()||q.y()+2<=r.y(),"STB rectangles disjoint");}}
            font=memCalloc(32);require(stbtt_GetNumberOfFonts(font)==0&&stbtt_GetFontOffsetForIndex(font,0)==-1,"STB invalid font header rejected");mask|=64;
            for(int i=0;i<12;++i){ByteBuffer decodedAgain=stbi_load_from_memory(source,slot(gx),slot(gy),slot(gc),4);
                try{pixels(decodedAgain,4);}finally{if(decodedAgain!=null)stbi_image_free(decodedAgain);}}
            canary(gx);canary(gy);canary(gc);nstbi_image_free(0);
        }finally {
            if(rects!=null)rects.free();if(nodes!=null)nodes.free();if(context!=null)context.free();if(callback!=null)callback.free();
            if(rgb!=null)stbi_image_free(rgb);if(rgba!=null)stbi_image_free(rgba);
            memFree(source);memFree(roundtrip);memFree(resized);memFree(invalid);memFree(font);memFree(gx);memFree(gy);memFree(gc);
        }
        return mask|128;
    }
    public static int run(String jar)throws Exception {
        checks=0;int[] value={-1};Throwable[] failure={null};
        Thread thread=new Thread(()->{try{value[0]=worker(jar);}catch(Throwable problem){failure[0]=problem;}},"PS4-Java-STB");
        thread.start();thread.join();
        if(failure[0] instanceof Error)throw (Error)failure[0];if(failure[0] instanceof Exception)throw (Exception)failure[0];
        require(failure[0]==null&&value[0]>=0&&value[0]<=255,"STB joined result");return value[0];
    }
    public static int checks(){return checks;}
}
