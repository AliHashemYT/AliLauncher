import java.lang.module.*;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.file.*;
import java.util.*;
import java.util.function.Function;
import java.util.zip.ZipFile;
import jdk.internal.jimage.ImageReader;

/** Exact image delta plus real bootstrap/platform mapping-function execution. */
class ImageAudit {
    static final Set<String> BOOT=Set.of("java.base","java.logging","java.management","java.xml","java.desktop","jdk.unsupported");
    static final Set<String> PLATFORM=Set.of("jdk.zipfs","jdk.crypto.ec");
    static final Set<String> PRIOR=Set.of("java.base","java.logging","java.management","java.xml","java.desktop","jdk.unsupported","jdk.zipfs");
    static final String PREFIX="jdk/internal/module/ModuleLoaderMap";
    static final Set<String> FAMILY=Set.of(PREFIX+".class",PREFIX+"$Mapper.class",PREFIX+"$Modules.class");
    static final Set<String> METADATA=Set.of("/java.base/jdk/internal/module/SystemModulesMap.class","/java.base/jdk/internal/module/SystemModules$all.class");
    static class Loader extends ClassLoader {
        final Path root;Loader(Path p){root=p;}
        protected Class<?> loadClass(String name,boolean resolve) throws ClassNotFoundException {
            if(!name.startsWith("jdk.internal.module.ModuleLoaderMap"))return super.loadClass(name,resolve);
            synchronized(getClassLoadingLock(name)) {
                Class<?> c=findLoadedClass(name);
                if(c==null)try {byte[] bytes=Files.readAllBytes(root.resolve(name.replace('.','/')+".class"));c=defineClass(name,bytes,0,bytes.length);}
                catch(Exception e){throw new ClassNotFoundException(name,e);}
                if(resolve)resolveClass(c);return c;
            }
        }
    }
    static int mapping(Path root) throws Exception {
        Class<?> map=Class.forName("jdk.internal.module.ModuleLoaderMap",true,new Loader(root));
        if(!map.getMethod("bootModules").invoke(null).equals(BOOT)||!map.getMethod("platformModules").invoke(null).equals(PLATFORM))throw new AssertionError("loader sets");
        Set<String> all=new HashSet<>(BOOT);all.addAll(PLATFORM);
        Configuration configuration=Configuration.empty().resolve(ModuleFinder.ofSystem(),ModuleFinder.of(),all);
        Method method=map.getDeclaredMethod("mappingFunction",Configuration.class);method.setAccessible(true);
        @SuppressWarnings("unchecked") Function<String,ClassLoader> mapper=(Function<String,ClassLoader>)method.invoke(null,configuration);
        for(String name:BOOT)if(mapper.apply(name)!=null)throw new AssertionError("nonboot "+name);
        for(String name:PLATFORM)if(mapper.apply(name)!=ClassLoader.getPlatformClassLoader())throw new AssertionError("wrong platform loader "+name);
        return 10;
    }
    static Set<String> entries(ImageReader image) {
        Set<String> result=new TreeSet<>();for(String name:image.getEntryNames())if(!name.startsWith("/packages")&&!name.startsWith("/modules"))result.add(name);return result;
    }
    static byte[] read(ImageReader image,String name) throws Exception {
        var location=image.findLocation(name);if(location==null)throw new AssertionError(name);return image.getResource(location);
    }
    public static void main(String[] args) throws Exception {
        if(args[0].equals("map")){mapping(Path.of(args[1]));System.out.println("MAP_OK");return;}
        int preserved=0,metadata=0,loaderChanged=0,added=0;
        Set<String> all=new HashSet<>(BOOT);all.addAll(PLATFORM);
        try(ImageReader image=ImageReader.open(Path.of(args[0]));ImageReader old=ImageReader.open(Path.of(args[1]));ZipFile jmod=new ZipFile(args[3])) {
            if(!Set.of(image.getModuleNames()).equals(all)||!Set.of(old.getModuleNames()).equals(PRIOR))throw new AssertionError("module sets");
            Set<String> current=entries(image),prior=entries(old),delta=new TreeSet<>(current);delta.removeAll(prior);
            if(!current.containsAll(prior))throw new AssertionError("missing old resource");
            for(String name:prior) {
                byte[] bytes=read(image,name);String local=name.startsWith("/java.base/")?name.substring(11):"";
                if(FAMILY.contains(local)) {
                    if(!Arrays.equals(bytes,Files.readAllBytes(Path.of(args[4]).resolve(local))))throw new AssertionError("loader bytes");
                    if(!Arrays.equals(bytes,read(old,name)))loaderChanged++;
                } else if(METADATA.contains(name)) {
                    if(ByteBuffer.wrap(bytes).getShort(6)!=52)throw new AssertionError("metadata version");metadata++;
                } else {if(!Arrays.equals(bytes,read(old,name)))throw new AssertionError("changed old resource "+name);preserved++;}
            }
            Set<String> expected=new TreeSet<>();
            try(var paths=Files.walk(Path.of(args[2]))) {
                for(Path p:paths.filter(Files::isRegularFile).toList()) {
                    String local=Path.of(args[2]).relativize(p).toString().replace('\\','/'),name="/jdk.crypto.ec/"+local;expected.add(name);
                    byte[] actual=read(image,name),source=Files.readAllBytes(p);
                    if(local.equals("module-info.class")) {
                        byte[] descriptor=jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                        ModuleDescriptor a=ModuleDescriptor.read(ByteBuffer.wrap(actual)),b=ModuleDescriptor.read(ByteBuffer.wrap(source));
                        if(!Arrays.equals(actual,descriptor)||!a.name().equals("jdk.crypto.ec")||!a.provides().equals(b.provides())||!a.requires().equals(b.requires())||!a.exports().equals(b.exports())||!a.rawVersion().orElse("").equals("17.0.20"))throw new AssertionError("EC descriptor");
                    }else if(!Arrays.equals(actual,source))throw new AssertionError("new class "+local);
                    added++;
                }
            }
            if(!delta.equals(expected)||added!=88||loaderChanged<1||loaderChanged>3||metadata!=2||preserved<9000)throw new AssertionError("resource coverage");
        }
        int mappings=mapping(Path.of(args[4]));
        System.out.println("{\"status\":\"passed\",\"preservedResources\":"+preserved+",\"changedLoaderClasses\":"+loaderChanged+",\"jlinkMetadataClasses\":"+metadata+",\"addedEcResources\":"+added+",\"actualMappingChecks\":"+mappings+"}");
    }
}
