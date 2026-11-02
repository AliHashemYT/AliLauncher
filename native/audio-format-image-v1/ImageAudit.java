import java.lang.module.ModuleDescriptor;
import java.nio.ByteBuffer;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;
import jdk.internal.jimage.ImageReader;

/** Account for every resource; only two source classes plus metadata may change. */
class ImageAudit {
    static final Set<String> MODULES=Set.of("java.base","java.logging","java.management","java.xml","java.desktop","jdk.unsupported");
    static final Set<String> ADDED=Set.of("/java.desktop/javax/sound/sampled/AudioFormat.class","/java.desktop/javax/sound/sampled/AudioFormat$Encoding.class");
    static final Set<String> METADATA=Set.of("/java.base/jdk/internal/module/SystemModulesMap.class","/java.base/jdk/internal/module/SystemModules$all.class");
    static byte[] read(ImageReader image,String name) throws Exception {
        var location=image.findLocation(name);if(location==null)throw new AssertionError(name);return image.getResource(location);
    }
    static Set<String> entries(ImageReader image) {
        Set<String> result=new TreeSet<>();for(String name:image.getEntryNames())if(!name.startsWith("/packages")&&!name.startsWith("/modules"))result.add(name);return result;
    }
    public static void main(String[] args) throws Exception {
        int preserved=0,metadata=0,desktop=0;
        try(ImageReader image=ImageReader.open(Path.of(args[0]));ImageReader old=ImageReader.open(Path.of(args[1]));ZipFile jmod=new ZipFile(args[3])) {
            if(!Set.of(image.getModuleNames()).equals(MODULES)||!Set.of(old.getModuleNames()).equals(MODULES))throw new AssertionError("modules");
            Set<String> current=entries(image),prior=entries(old),delta=new TreeSet<>(current);delta.removeAll(prior);
            if(!current.containsAll(prior)||!delta.equals(ADDED))throw new AssertionError("resource set");
            for(String name:prior) {
                byte[] bytes=read(image,name);
                if(METADATA.contains(name)) {
                    if(ByteBuffer.wrap(bytes).getShort(6)!=52)throw new AssertionError("metadata version");++metadata;
                }else if(name.equals("/java.desktop/module-info.class")) {
                    byte[] expected=jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                    if(!Arrays.equals(bytes,expected))throw new AssertionError("desktop descriptor bytes");
                    ModuleDescriptor descriptor=ModuleDescriptor.read(ByteBuffer.wrap(bytes));
                    if(!descriptor.name().equals("java.desktop")||!descriptor.exports().stream().map(ModuleDescriptor.Exports::source).collect(java.util.stream.Collectors.toSet()).equals(Set.of("java.beans","javax.sound.sampled"))||!descriptor.rawVersion().orElse("").equals("17.0.20"))throw new AssertionError("descriptor exports");
                    ++desktop;
                }else {if(!Arrays.equals(bytes,read(old,name)))throw new AssertionError("changed old resource "+name);++preserved;}
            }
            for(String name:ADDED) {
                String relative=name.substring("/java.desktop/".length());byte[] bytes=read(image,name);
                if(!Arrays.equals(bytes,Files.readAllBytes(Path.of(args[2]).resolve(relative)))||!Arrays.equals(bytes,jmod.getInputStream(jmod.getEntry("classes/"+relative)).readAllBytes()))throw new AssertionError("new class "+name);
            }
            if(metadata!=2||desktop!=1||preserved<9000)throw new AssertionError("coverage");
        }
        System.out.println("{\"status\":\"passed\",\"preservedResources\":"+preserved+",\"jlinkMetadataClasses\":"+metadata+",\"changedDesktopDescriptors\":"+desktop+",\"addedSourceClasses\":2}");
    }
}
