package org.lwjgl.stb.fonts;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import java.nio.IntBuffer;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Properties;
import org.lwjgl.stb.*;
import org.lwjgl.system.Checks;
import org.lwjgl.system.Library;
import static org.lwjgl.stb.STBTruetype.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Separate trusted-font probe: approved full-font parsing and bounded native header negatives. */
public final class Ps4JavaSTBFontSession {
    private static final String SHA="8809dcad25318225052f88333e208c5aad4adcb7b2c934c135735ec19aa410b4";
    private static final int SIZE=35220, CANARY=0x2ea74d91, PAD=16;
    private static int checks, bitmapAllocations, bitmapFrees, packBegins, packEnds;
    private static String atlasSha, glyphSha;
    private static void require(boolean value,String what){if(!value)throw new AssertionError(what);++checks;}
    private static String digest(byte[] bytes)throws Exception {
        byte[] value=MessageDigest.getInstance("SHA-256").digest(bytes);StringBuilder result=new StringBuilder();
        for(byte b:value){int x=b&255;result.append("0123456789abcdef".charAt(x>>>4)).append("0123456789abcdef".charAt(x&15));}return result.toString();
    }
    private static byte[] copy(ByteBuffer source){byte[] bytes=new byte[source.remaining()];source.duplicate().get(bytes);return bytes;}
    private static byte[] resource(String name)throws Exception {
        try(InputStream input=Ps4JavaSTBFontSession.class.getResourceAsStream("/stb-font/"+name)){
            require(input!=null,"font resource exists");ByteArrayOutputStream output=new ByteArrayOutputStream();byte[] block=new byte[4096];int count;
            while((count=input.read(block))!=-1){require(output.size()+count<=131072,"font resource bound");output.write(block,0,count);}return output.toByteArray();
        }
    }
    private static int[] expected(Properties p,int cp){String[] parts=p.getProperty("cp."+cp).split(",");int[] row=new int[parts.length];for(int i=0;i<parts.length;++i)row[i]=Integer.parseInt(parts[i]);return row;}
    private static int number(Properties p,String key){return Integer.parseInt(p.getProperty("font."+key));}
    private static boolean approved(byte[] bytes)throws Exception{return bytes.length==SIZE&&digest(bytes).equals(SHA);}
    private static void origin(Class<?> type,File expected)throws Exception {
        require(type.getClassLoader()==ClassLoader.getSystemClassLoader()&&type.getProtectionDomain().getCodeSource().getLocation().toURI().equals(expected.toURI()),"font class origin: "+type.getName());
    }
    private static void rejected(Runnable call,String what){boolean rejected=false;try{call.run();}catch(IllegalArgumentException expected){rejected=true;}require(rejected,what);}
    private static final class Memory {
        final ArrayList<ByteBuffer> bytes=new ArrayList<>();final ArrayList<IntBuffer> ints=new ArrayList<>();final ArrayList<FloatBuffer> floats=new ArrayList<>();
        ByteBuffer allocate(int n){ByteBuffer b=memAlloc(n);bytes.add(b);return b;}
        IntBuffer integer(){IntBuffer b=memAllocInt(3);ints.add(b);b.put(0,CANARY).put(1,-17).put(2,CANARY);return b;}
        FloatBuffer floating(){FloatBuffer b=memAllocFloat(3);floats.add(b);b.put(0,Float.intBitsToFloat(CANARY)).put(1,0).put(2,Float.intBitsToFloat(CANARY));return b;}
        void close(){for(FloatBuffer b:floats)memFree(b);for(IntBuffer b:ints)memFree(b);for(ByteBuffer b:bytes)memFree(b);floats.clear();ints.clear();bytes.clear();}
    }
    private static final class Guard {
        final ByteBuffer raw,payload;final int size;
        Guard(Memory m,int n){size=n;raw=m.allocate(n+2*PAD);for(int i=0;i<raw.capacity();++i)raw.put(i,(byte)0x5d);raw.position(PAD).limit(PAD+n);payload=raw.slice();raw.clear();for(int i=0;i<n;++i)payload.put(i,(byte)0);}
        void check(){for(int i=0;i<PAD;++i)require(raw.get(i)==0x5d&&raw.get(PAD+size+i)==0x5d,"font native byte bounds");}
    }
    private static IntBuffer slot(IntBuffer b){b.position(1).limit(2);return b.slice();}
    private static FloatBuffer slot(FloatBuffer b){b.position(1).limit(2);return b.slice();}
    private static void guards(IntBuffer[] values){for(IntBuffer b:values){b.clear();require(b.get(0)==CANARY&&b.get(2)==CANARY,"font native integer bounds");}}
    private static void guards(FloatBuffer... values){for(FloatBuffer b:values){b.clear();require(Float.floatToRawIntBits(b.get(0))==CANARY&&Float.floatToRawIntBits(b.get(2))==CANARY,"font native float bounds");}}
    private static int v(IntBuffer b){return b.get(1);}
    private static void equal(ByteBuffer a,ByteBuffer b,String what){require(a.remaining()==b.remaining(),what+" capacity");for(int i=0;i<a.remaining();++i)require(a.get(i)==b.get(i),what+" pixels");}
    private static void nonempty(ByteBuffer a){int nonzero=0,partial=0;for(int i=0;i<a.remaining();++i){int x=a.get(i)&255;if(x>0)++nonzero;if(x>0&&x<255)++partial;}require(nonzero>8&&partial>4&&nonzero<a.remaining(),"font raster coverage and antialiasing");}

    private static byte[] atlas(Memory memory,ByteBuffer font,STBTTFontinfo info,Properties expected,boolean tiny)throws Exception {
        int width=tiny?8:512,height=tiny?8:512,count=tiny?1:95;
        Guard image=new Guard(memory,width*height),contextBytes=new Guard(memory,STBTTPackContext.SIZEOF),charsBytes=new Guard(memory,count*STBTTPackedchar.SIZEOF);
        STBTTPackContext context=STBTTPackContext.create(memAddress(contextBytes.payload));STBTTPackedchar.Buffer chars=STBTTPackedchar.create(memAddress(charsBytes.payload),count);
        boolean began=false;
        try {
            require(stbtt_PackBegin(context,image.payload,width,height,0,1,0),"font atlas begin");began=true;++packBegins;
            stbtt_PackSetOversampling(context,2,2);stbtt_PackSetSkipMissingCodepoints(context,true);
            boolean packed=stbtt_PackFontRange(context,font,0,28,tiny?65:32,chars);
            require(packed!=tiny,tiny?"font small atlas exhaustion rejected":"font ASCII atlas packed");
            image.check();contextBytes.check();charsBytes.check();
            if(tiny)return copy(image.payload);
            nonempty(image.payload);
            float scale=stbtt_ScaleForPixelHeight(info,28);
            for(int i=0;i<count;++i){STBTTPackedchar c=chars.get(i);int x0=c.x0()&65535,y0=c.y0()&65535,x1=c.x1()&65535,y1=c.y1()&65535;
                require(x0>=0&&y0>=0&&x1>=x0&&y1>=y0&&x1<=width&&y1<=height,"font packed rectangle bounds");
                require(Float.isFinite(c.xadvance())&&Math.abs(c.xadvance()-expected(expected,i+32)[1]*scale)<0.0001f,"font packed advance matches independent hmtx");
                if(i>0)require(x1>x0&&y1>y0,"font printable atlas rectangle");
                for(int j=1;j<i;++j){STBTTPackedchar q=chars.get(j);require(x1<=(q.x0()&65535)||(q.x1()&65535)<=x0||y1<=(q.y0()&65535)||(q.y1()&65535)<=y0,"font packed rectangles disjoint");}
            }
            FloatBuffer gx=memory.floating(),gy=memory.floating();Guard quadBytes=new Guard(memory,STBTTAlignedQuad.SIZEOF);STBTTAlignedQuad quad=STBTTAlignedQuad.create(memAddress(quadBytes.payload));
            gx.put(1,11);gy.put(1,29);float pen=11;
            for(int cp:new int[]{65,98,101,108}){STBTTPackedchar c=chars.get(cp-32);stbtt_GetPackedQuad(chars,width,height,cp-32,slot(gx),slot(gy),quad,false);pen+=c.xadvance();
                require(Math.abs(gx.get(1)-pen)<0.0001f&&gy.get(1)==29,"font packed quad pen advance");
                require(quad.x1()>quad.x0()&&quad.y1()>quad.y0()&&quad.s0()>=0&&quad.t0()>=0&&quad.s1()<=1&&quad.t1()<=1,"font packed quad extent and UV");
                require(Math.abs(quad.s0()-(c.x0()&65535)/(float)width)<0.000001f&&Math.abs(quad.t1()-(c.y1()&65535)/(float)height)<0.000001f,"font packed quad maps atlas");guards(gx,gy);quadBytes.check();
            }
            rejected(()->stbtt_GetPackedQuad(chars,width,height,count,slot(gx),slot(gy),quad,false),"font generated quad index check");
            return copy(image.payload);
        }finally{if(began){stbtt_PackEnd(context);++packEnds;}contextBytes.check();image.check();charsBytes.check();}
    }

    private static int worker(String jar)throws Exception {
        File own=new File(jar),parent=own.getParentFile();
        require("Orbis".equals(System.getProperty("os.name"))&&"amd64".equals(System.getProperty("os.arch")),"font platform loader");
        origin(Ps4JavaSTBFontSession.class,own);origin(STBTruetype.class,new File(parent,"lwjgl-orbis-stb-3.3.1.jar"));origin(Library.class,new File(parent,"lwjgl-orbis-core-3.3.1.jar"));
        byte[] source=resource("Abel-Regular.ttf");if(Boolean.getBoolean("ps4java.stb.font.corruptFixture"))source[0]=0x42;
        require(approved(source),"trusted font SHA-256 gate");require(Checks.CHECKS,"font generated API checks enabled");
        Properties expected=new Properties();try(InputStream input=Ps4JavaSTBFontSession.class.getResourceAsStream("/stb-font/expected.properties")){expected.load(input);}
        require(expected.getProperty("font.sha256").equals(SHA)&&number(expected,"bytes")==SIZE,"font independent metadata binding");
        Memory memory=new Memory();int mask=0;
        try {
            Guard fontBytes=new Guard(memory,SIZE);fontBytes.payload.put(source).flip();ByteBuffer font=fontBytes.payload;
            Guard infoBytes=new Guard(memory,STBTTFontinfo.SIZEOF);STBTTFontinfo info=STBTTFontinfo.create(memAddress(infoBytes.payload));
            require(stbtt_GetNumberOfFonts(font)==1&&stbtt_GetFontOffsetForIndex(font,0)==0&&stbtt_GetFontOffsetForIndex(font,1)==-1,"font collection header");
            require(stbtt_InitFont(info,font,0),"font native initialization");infoBytes.check();fontBytes.check();mask|=1;
            IntBuffer[] out=new IntBuffer[8];for(int i=0;i<out.length;++i)out[i]=memory.integer();
            stbtt_GetFontVMetrics(info,slot(out[0]),slot(out[1]),slot(out[2]));require(v(out[0])==number(expected,"ascent")&&v(out[1])==number(expected,"descent")&&v(out[2])==number(expected,"lineGap"),"font independent vertical metrics");guards(out);
            String[] fontBox=expected.getProperty("font.box").split(",");stbtt_GetFontBoundingBox(info,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));for(int i=0;i<4;++i)require(v(out[i])==Integer.parseInt(fontBox[i]),"font independent overall box");guards(out);
            for(int cp:new int[]{32,65,103,233,937,0x10ffff}){int[] row=expected(expected,cp);int g=stbtt_FindGlyphIndex(info,cp);require(g==row[0],"font independent cmap glyph");
                stbtt_GetGlyphHMetrics(info,g,slot(out[0]),slot(out[1]));require(v(out[0])==row[1]&&v(out[1])==row[2],"font independent glyph hmetrics");guards(out);
                stbtt_GetCodepointHMetrics(info,cp,slot(out[0]),slot(out[1]));require(v(out[0])==row[1]&&v(out[1])==row[2],"font codepoint hmetrics");guards(out);
                boolean box=stbtt_GetGlyphBox(info,g,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));require(box==(row[7]==0)&&stbtt_IsGlyphEmpty(info,g)==(row[7]==1),"font empty glyph semantics");
                if(box)for(int i=0;i<4;++i)require(v(out[i])==row[3+i],"font independent glyf bounds");guards(out);
            }mask|=2|4;
            ByteBuffer undersized=memory.allocate(1);
            for(int cp:new int[]{65,103,233})for(float pixels:new float[]{16,32,48}){
                int[] row=expected(expected,cp);int g=row[0];float scale=stbtt_ScaleForPixelHeight(info,pixels);
                require(Float.isFinite(scale)&&scale>0&&Math.abs(scale-pixels/(number(expected,"ascent")-number(expected,"descent")))<0.000001f,"font pixel-height scale");
                float em=stbtt_ScaleForMappingEmToPixels(info,pixels);require(Math.abs(em-pixels/number(expected,"unitsPerEm"))<0.000001f,"font em scale");
                stbtt_GetGlyphBitmapBox(info,g,scale,scale,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));
                int bx=(int)Math.floor(row[3]*scale),by=(int)Math.floor(-row[6]*scale),bw=(int)Math.ceil(row[5]*scale)-bx,bh=(int)Math.ceil(-row[4]*scale)-by;
                require(v(out[0])==bx&&v(out[1])==by&&v(out[2])-bx==bw&&v(out[3])-by==bh,"font independent raster bounds");guards(out);
                ByteBuffer bitmap=stbtt_GetGlyphBitmap(info,scale,scale,g,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));if(bitmap!=null)++bitmapAllocations;
                try {
                    require(bitmap!=null&&v(out[0])==bw&&v(out[1])==bh&&v(out[2])==bx&&v(out[3])==by&&bitmap.remaining()==bw*bh,"font allocated bitmap shape");guards(out);nonempty(bitmap);
                    Guard made=new Guard(memory,(bw+5)*bh);for(int i=0;i<made.size;++i)made.payload.put(i,(byte)0x3c);
                    stbtt_MakeGlyphBitmap(info,made.payload,bw,bh,bw+5,scale,scale,g);for(int y=0;y<bh;++y){for(int x=0;x<bw;++x)require(made.payload.get(y*(bw+5)+x)==bitmap.get(y*bw+x),"font caller raster equals allocated raster");for(int x=bw;x<bw+5;++x)require(made.payload.get(y*(bw+5)+x)==0x3c,"font raster row padding");}made.check();
                    ByteBuffer code=stbtt_GetCodepointBitmap(info,scale,scale,cp,slot(out[4]),slot(out[5]),slot(out[6]),slot(out[7]));if(code!=null)++bitmapAllocations;
                    try{require(code!=null,"font codepoint raster exists");equal(bitmap,code,"font glyph/codepoint raster");guards(out);}finally{if(code!=null){stbtt_FreeBitmap(code);++bitmapFrees;}}
                    if(cp==65&&pixels==32)glyphSha=digest(copy(bitmap));
                    rejected(()->stbtt_MakeGlyphBitmap(info,undersized,bw,bh,bw,scale,scale,g),"font generated raster output capacity check");
                }finally{if(bitmap!=null){stbtt_FreeBitmap(bitmap);++bitmapFrees;}}
                ByteBuffer sub=stbtt_GetGlyphBitmapSubpixel(info,scale,scale,0.25f,0.5f,g,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));if(sub!=null)++bitmapAllocations;
                try{require(sub!=null,"font subpixel raster exists");guards(out);int sw=v(out[0]),sh=v(out[1]);Guard made=new Guard(memory,sw*sh);stbtt_MakeGlyphBitmapSubpixel(info,made.payload,sw,sh,sw,scale,scale,0.25f,0.5f,g);equal(sub,made.payload,"font subpixel get/make raster");nonempty(sub);made.check();}
                finally{if(sub!=null){stbtt_FreeBitmap(sub);++bitmapFrees;}}
            }mask|=8|16;
            byte[] first=atlas(memory,font,info,expected,false);atlasSha=digest(first);byte[] second=atlas(memory,font,info,expected,false);require(digest(second).equals(atlasSha),"font repeated atlas exact SHA-256");mask|=32;
            atlas(memory,font,info,expected,true);Guard smallContext=new Guard(memory,STBTTPackContext.SIZEOF);STBTTPackContext context=STBTTPackContext.create(memAddress(smallContext.payload));
            rejected(()->stbtt_PackBegin(context,undersized,512,512,0,1,0),"font generated atlas output capacity check");smallContext.check();mask|=64;
            for(int length:new int[]{0,1,4,12,100,SIZE-1}){byte[] truncated=new byte[length];System.arraycopy(source,0,truncated,0,length);require(!approved(truncated),"font truncated input blocked before native parser");}
            byte[] changed=source.clone();changed[changed.length-1]^=1;require(!approved(changed),"font modified approved-size input blocked before native parser");
            Guard invalidHeader=new Guard(memory,32);require(stbtt_GetNumberOfFonts(invalidHeader.payload)==0&&stbtt_GetFontOffsetForIndex(invalidHeader.payload,0)==-1,"font safe invalid magic native header rejection");invalidHeader.check();
            // Zero-table SFNT: find_table reads only the allocated six-byte prefix and never follows offsets.
            invalidHeader.payload.put(1,(byte)1);require(stbtt_GetNumberOfFonts(invalidHeader.payload)==1,"font zero-table safe SFNT signature");require(!stbtt_InitFont(info,invalidHeader.payload,0),"font safe missing-table native init rejection");invalidHeader.check();infoBytes.check();mask|=128;
            for(int repeat=0;repeat<12;++repeat){require(stbtt_InitFont(info,font,0),"font repeated initialization");float scale=stbtt_ScaleForPixelHeight(info,32);ByteBuffer bitmap=stbtt_GetGlyphBitmap(info,scale,scale,36,slot(out[0]),slot(out[1]),slot(out[2]),slot(out[3]));if(bitmap!=null)++bitmapAllocations;
                try{require(bitmap!=null&&digest(copy(bitmap)).equals(glyphSha),"font repeated raster exact SHA-256");guards(out);}finally{if(bitmap!=null){stbtt_FreeBitmap(bitmap);++bitmapFrees;}}}
            fontBytes.check();infoBytes.check();require(bitmapAllocations==bitmapFrees&&packBegins==packEnds,"font native bitmap and pack resource balance");
        }finally{memory.close();require(memory.bytes.isEmpty()&&memory.ints.isEmpty()&&memory.floats.isEmpty(),"font owned direct buffers released");}
        return mask|256;
    }
    public static synchronized int run(String jar)throws Exception {
        checks=0;bitmapAllocations=bitmapFrees=packBegins=packEnds=0;atlasSha=glyphSha=null;int[] result={-1};Throwable[] failure={null};
        Thread thread=new Thread(()->{try{result[0]=worker(jar);}catch(Throwable problem){failure[0]=problem;}},"PS4-Java-STB-Font");thread.start();thread.join();
        if(failure[0] instanceof Error)throw (Error)failure[0];if(failure[0] instanceof Exception)throw (Exception)failure[0];require(failure[0]==null&&result[0]==511,"font joined complete result");return result[0];
    }
    public static int checks(){return checks;}
    public static int bitmapAllocations(){return bitmapAllocations;}
    public static int bitmapFrees(){return bitmapFrees;}
    public static int packBegins(){return packBegins;}
    public static int packEnds(){return packEnds;}
    public static String atlasSha256(){return atlasSha;}
    public static String glyphSha256(){return glyphSha;}
}
