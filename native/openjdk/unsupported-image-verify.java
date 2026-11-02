/* Structural verifier only; candidate runtime classes are never executed here. */
import java.nio.file.*;
import java.util.*;
import jdk.internal.jimage.ImageReader;
class UnsupportedImageVerifier {
    static byte[] resource(ImageReader r,String name) throws Exception {
        var at=r.findLocation(name);if(at==null)throw new AssertionError("Missing image resource "+name);
        return r.getResource(at);
    }
    public static void main(String[] args) throws Exception {
        int unchanged=0,extra=0;Set<String> expected=new TreeSet<>();
        Path classes=Path.of(args[2]);
        try(var files=Files.walk(classes)){for(Path file:files.filter(p->p.toString().endsWith(".class")).toList())
            expected.add("/jdk.unsupported/"+classes.relativize(file).toString().replace('\\','/'));}
        Set<String> observed=new TreeSet<>(),metadata=new TreeSet<>();
        try(ImageReader image=ImageReader.open(Path.of(args[0]));ImageReader old=ImageReader.open(Path.of(args[1]))) {
            for(String name:old.getEntryNames()) {
                if(!name.startsWith("/java.base/"))continue;
                byte[] value=resource(image,name);
                if(name.equals("/java.base/jdk/internal/module/SystemModulesMap.class")||
                   name.equals("/java.base/jdk/internal/module/SystemModules$all.class")) {metadata.add(name);continue;}
                if(!Arrays.equals(value,resource(old,name)))throw new AssertionError("Changed baseline resource "+name);
                ++unchanged;
            }
            for(String name:image.getEntryNames()) {
                if(name.startsWith("/jdk.unsupported/")) {
                    observed.add(name);byte[] value=resource(image,name);
                    if(name.equals("/jdk.unsupported/module-info.class")) {
                        if(!java.lang.module.ModuleDescriptor.read(java.nio.ByteBuffer.wrap(value)).name().equals("jdk.unsupported"))throw new AssertionError();
                    } else if(!Arrays.equals(value,Files.readAllBytes(classes.resolve(name.substring("/jdk.unsupported/".length())))))throw new AssertionError("Changed source class "+name);
                    if(value.length<8||value[6]!=0||value[7]!=61)throw new AssertionError("Wrong class version");++extra;
                }else if(name.startsWith("/java.base/")) {
                    if(old.findLocation(name)==null)throw new AssertionError("Unexpected base class "+name);
                }else if(!name.startsWith("/packages")&&!name.startsWith("/modules"))throw new AssertionError("Unexpected module "+name);
            }
        }
        if(!observed.equals(expected)||metadata.size()!=2)throw new AssertionError("Incomplete image audit");
        System.out.println("{\"status\":\"passed\",\"unchangedBaseResources\":"+unchanged+",\"unsupportedClasses\":"+extra+",\"regeneratedMetadataClasses\":2}");
    }
}
