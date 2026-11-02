package org.lwjgl.stb.gpu;
import java.nio.file.*;
public final class StbGpuReference {
    public static void main(String[] args)throws Exception {
        boolean expectedFailure=!args[4].equals("success");int completed=0;
        for(int i=0;i<(expectedFailure?1:2);i++){
            StbTextureData data=null;
            try {
                data=StbTextureData.prepare(args[0],args[1],args[2]);
                if(expectedFailure)throw new RuntimeException("unexpected accepted fixture");
                if(data.pngAllocations!=1||data.pngFrees!=0||data.packBegins!=1||data.packEnds!=1||data.glyphs!=95)throw new AssertionError("reference resource counts");
                if(i==0){Files.write(Paths.get(args[3],"canvas.rgba"),StbTextureData.bytes(data.canvas));Files.write(Paths.get(args[3],"decoded.rgba"),StbTextureData.bytes(data.image));}
                System.out.println("STB_GPU_DATA_PASS checks="+data.checks+" atlasNonzero="+data.atlasNonzero+" atlasPartial="+data.atlasPartial+" atlasSha="+data.atlasSha+" canvasSha="+data.canvasSha);++completed;
            }catch(AssertionError|UnsatisfiedLinkError failure){if(!expectedFailure)throw failure;System.out.println("STB_GPU_DATA_REJECT "+args[4]+" "+failure.getClass().getName());}
            finally {if(data!=null){data.close();if(data.pngAllocations!=data.pngFrees)throw new AssertionError("PNG not freed");}}
        }
        if(!expectedFailure&&completed!=2)throw new AssertionError("repeat data worker incomplete");
        System.out.println("STB_GPU_REFERENCE_PASS "+args[4]);
    }
}
