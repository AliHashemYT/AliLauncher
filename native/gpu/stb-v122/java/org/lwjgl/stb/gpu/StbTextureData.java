package org.lwjgl.stb.gpu;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import java.security.MessageDigest;
import org.lwjgl.stb.*;
import org.lwjgl.system.*;
import static org.lwjgl.stb.STBImage.*;
import static org.lwjgl.stb.STBTruetype.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Trusted, pinned PNG/font resources decoded by the actual LWJGL STB JNI. */
public final class StbTextureData implements AutoCloseable {
    static final int WIDTH=640, HEIGHT=360, ATLAS=512;
    static final String FONT_SHA="8809dcad25318225052f88333e208c5aad4adcb7b2c934c135735ec19aa410b4";
    static final int[] PNG_RGBA={255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255};
    private static final long CANARY=0x634ca7296429558cL;
    public ByteBuffer image, canvas;
    public int pngAllocations,pngFrees,packBegins,packEnds,atlasNonzero,atlasPartial,glyphs,checks;
    public String atlasSha,canvasSha;
    private ByteBuffer source,fontRaw,atlasRaw,charsRaw,contextRaw;
    private IntBuffer dimensions;
    private boolean closed;
    void require(boolean condition,String message){if(!condition)throw new AssertionError(message);++checks;}
    static String digest(byte[] data)throws Exception {
        byte[] hash=MessageDigest.getInstance("SHA-256").digest(data);StringBuilder text=new StringBuilder();
        for(byte b:hash){text.append("0123456789abcdef".charAt((b&255)>>>4));text.append("0123456789abcdef".charAt(b&15));}return text.toString();
    }
    static byte[] bytes(ByteBuffer data){byte[] copy=new byte[data.capacity()];data.duplicate().clear().get(copy);return copy;}
    static byte[] resource(String name,int bound)throws Exception {
        try(InputStream input=StbTextureData.class.getResourceAsStream("/stb-gpu/"+name)){
            if(input==null)throw new AssertionError("missing trusted resource");ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] block=new byte[4096];int n;
            while((n=input.read(block))!=-1){if(out.size()+n>bound)throw new AssertionError("resource bound");out.write(block,0,n);}return out.toByteArray();
        }
    }
    static void origin(Class<?> type,String jar)throws Exception {
        if(type.getClassLoader()!=ClassLoader.getSystemClassLoader() || !type.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()))throw new AssertionError("STB class origin");
    }
    private ByteBuffer guarded(int size){ByteBuffer raw=memAlloc(size+16);raw.putLong(0,CANARY).putLong(size+8,CANARY);raw.position(8).limit(size+8);ByteBuffer payload=raw.slice();memSet(memAddress(payload),0,size);raw.clear();return raw;}
    private static ByteBuffer payload(ByteBuffer raw){ByteBuffer copy=raw.duplicate();copy.position(8).limit(raw.capacity()-8);return copy.slice();}
    private void guard(ByteBuffer raw){require(raw.getLong(0)==CANARY&&raw.getLong(raw.capacity()-8)==CANARY,"STB native output guards");}
    private IntBuffer dimension(int i){IntBuffer copy=dimensions.duplicate();copy.position(3*i+1).limit(3*i+2);return copy.slice();}
    private void dimensionGuards(){for(int i=0;i<3;i++)require(dimensions.get(3*i)==0x2ea74d91&&dimensions.get(3*i+2)==0x2ea74d91,"PNG integer output guards");}
    public static StbTextureData prepare(String core,String stb,String jar)throws Exception {
        origin(StbTextureData.class,jar);origin(STBImage.class,stb);origin(STBTruetype.class,stb);origin(MemoryUtil.class,core);
        StbTextureData data=new StbTextureData();boolean success=false;
        try{data.load();success=true;return data;}finally{if(!success)data.close();}
    }
    private void load()throws Exception {
        require(Checks.CHECKS,"generated STB argument checks enabled");
        byte[] png=resource("quadrants.png",4096);
        require(png.length==75&&digest(png).equals("7f2538a6e81af23e034f8ca2efc2cb5f1d7d709f502fa30bdccfebe774e4ecab"),"pinned PNG before native decode");
        source=memAlloc(png.length);source.put(png).flip();dimensions=memAllocInt(9);
        for(int i=0;i<3;i++)dimensions.put(3*i,0x2ea74d91).put(3*i+1,-1).put(3*i+2,0x2ea74d91);
        require(stbi_info_from_memory(source,dimension(0),dimension(1),dimension(2)),"PNG metadata");dimensionGuards();
        require(dimensions.get(1)==2&&dimensions.get(4)==2&&dimensions.get(7)==4,"PNG metadata shape");
        image=stbi_load_from_memory(source,dimension(0),dimension(1),dimension(2),4);if(image!=null)++pngAllocations;
        require(image!=null&&image.remaining()==16,"PNG decoded shape");dimensionGuards();
        for(int i=0;i<16;i++)require((image.get(i)&255)==PNG_RGBA[i],"exact decoded PNG pixels");
        byte[] font=resource("Abel-Regular.ttf",65536);
        if(Boolean.getBoolean("ps4java.gpu.stb.corruptFont"))font[0]^=1;
        require(font.length==35220&&digest(font).equals(FONT_SHA),"trusted full-font hash before native parser");
        fontRaw=guarded(font.length);payload(fontRaw).put(font).flip();atlasRaw=guarded(ATLAS*ATLAS);
        charsRaw=guarded(95*STBTTPackedchar.SIZEOF);contextRaw=guarded(STBTTPackContext.SIZEOF);
        ByteBuffer atlas=payload(atlasRaw);STBTTPackedchar.Buffer chars=STBTTPackedchar.create(memAddress(payload(charsRaw)),95);
        STBTTPackContext context=STBTTPackContext.create(memAddress(payload(contextRaw)));boolean began=false;
        try {
            require(stbtt_PackBegin(context,atlas,ATLAS,ATLAS,0,1,0L),"font pack begin");began=true;++packBegins;
            stbtt_PackSetOversampling(context,1,1);stbtt_PackSetSkipMissingCodepoints(context,true);
            require(stbtt_PackFontRange(context,payload(fontRaw),0,48.0f,32,chars),"printable ASCII atlas");
            for(int i=0;i<95;i++){STBTTPackedchar c=chars.get(i);int x0=c.x0()&65535,y0=c.y0()&65535,x1=c.x1()&65535,y1=c.y1()&65535;
                require(x0>=0&&y0>=0&&x1>=x0&&y1>=y0&&x1<=ATLAS&&y1<=ATLAS&&Float.isFinite(c.xadvance())&&c.xadvance()>0,"font packed bounds and advance");
                if(i>0)require(x1>x0&&y1>y0,"printable glyph pixels");++glyphs;
            }
            for(int i=0;i<atlas.capacity();i++){int c=atlas.get(i)&255;if(c>0)++atlasNonzero;if(c>0&&c<255)++atlasPartial;}
            require(atlasNonzero>1000&&atlasPartial>100&&atlasNonzero<atlas.capacity(),"glyph coverage and antialiasing");
            atlasSha=digest(bytes(atlas));canvas=memAlloc(WIDTH*HEIGHT*4);
            for(int i=0;i<WIDTH*HEIGHT;i++){canvas.put(i*4,(byte)10).put(i*4+1,(byte)22).put(i*4+2,(byte)36).put(i*4+3,(byte)255);}
            line(chars,atlas,"PS4 JAVA",52,95);line(chars,atlas,"GPU IMAGE + FONT",52,160);line(chars,atlas,"OPEN SOURCE",52,225);
            // Original decoded PNG also appears in the font frame, with nearest sampling.
            for(int y=270;y<334;y++)for(int x=52;x<180;x++){int q=((y-270)/32)*2+(x-52)/64;for(int c=0;c<4;c++)canvas.put((y*WIDTH+x)*4+c,image.get(q*4+c));}
            // STB font bitmaps use top-down rows; OpenGL texture coordinates start below.
            for(int y=0;y<HEIGHT/2;y++)for(int x=0;x<WIDTH*4;x++){int a=y*WIDTH*4+x,b=(HEIGHT-1-y)*WIDTH*4+x;byte value=canvas.get(a);canvas.put(a,canvas.get(b));canvas.put(b,value);}
            canvasSha=digest(bytes(canvas));
        } finally {if(began){stbtt_PackEnd(context);++packEnds;}}
        guard(fontRaw);guard(atlasRaw);guard(charsRaw);guard(contextRaw);require(packBegins==1&&packEnds==1&&glyphs==95,"font pack cleanup");
    }
    private void line(STBTTPackedchar.Buffer chars,ByteBuffer atlas,String text,int x,int baseline){
        float pen=x;
        for(int k=0;k<text.length();k++){int cp=text.charAt(k);require(cp>=32&&cp<127,"ASCII text range");STBTTPackedchar ch=chars.get(cp-32);
            int sx=ch.x0()&65535,sy=ch.y0()&65535,w=(ch.x1()&65535)-sx,h=(ch.y1()&65535)-sy;
            int dx=Math.round(pen+ch.xoff()),dy=Math.round(baseline+ch.yoff());
            require(dx>=0&&dy>=0&&dx+w<=WIDTH&&dy+h<=HEIGHT,"bounded glyph canvas blit");
            for(int y=0;y<h;y++)for(int xx=0;xx<w;xx++){int coverage=atlas.get((sy+y)*ATLAS+sx+xx)&255;int at=((dy+y)*WIDTH+dx+xx)*4;
                int[] fg={80,255,190};for(int c=0;c<3;c++){int old=canvas.get(at+c)&255;canvas.put(at+c,(byte)((old*(255-coverage)+fg[c]*coverage+127)/255));}}
            pen+=ch.xadvance();
        }
    }
    public void close(){if(closed)return;closed=true;if(image!=null){stbi_image_free(image);image=null;++pngFrees;}memFree(canvas);canvas=null;memFree(contextRaw);memFree(charsRaw);memFree(atlasRaw);memFree(fontRaw);memFree(source);memFree(dimensions);contextRaw=charsRaw=atlasRaw=fontRaw=source=null;dimensions=null;}
}
