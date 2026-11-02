import java.lang.module.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.nio.ByteBuffer;
import java.util.zip.ZipFile;
import java.util.*;
import java.util.function.Function;
import jdk.internal.jimage.ImageReader;

/** Audit every resource and execute the actual source-built loader mapping. */
class ImageReference {
    static final Set<String> MODULES = Set.of("java.base", "java.logging", "java.management", "jdk.unsupported");
    static final Set<String> OLD = Set.of("java.base", "java.management", "jdk.unsupported");
    static final String PREFIX = "jdk/internal/module/ModuleLoaderMap";
    static final Set<String> FAMILY = Set.of(PREFIX+".class", PREFIX+"$Mapper.class", PREFIX+"$Modules.class");
    static final Set<String> METADATA = Set.of("/java.base/jdk/internal/module/SystemModulesMap.class", "/java.base/jdk/internal/module/SystemModules$all.class");
    static class Loader extends ClassLoader {
        final Path path;
        Loader(Path p) { path=p; }
        protected Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
            if (!name.startsWith("jdk.internal.module.ModuleLoaderMap")) return super.loadClass(name,resolve);
            synchronized(getClassLoadingLock(name)) {
                Class<?> c=findLoadedClass(name);
                if(c==null) try { byte[] b=Files.readAllBytes(path.resolve(name.replace('.','/')+".class")); c=defineClass(name,b,0,b.length); }
                catch(Exception e) { throw new ClassNotFoundException(name,e); }
                if(resolve)resolveClass(c);return c;
            }
        }
    }
    static Set<String> entries(ImageReader r) {
        Set<String> s=new TreeSet<>();
        for(String n:r.getEntryNames()) if(!n.startsWith("/packages")&&!n.startsWith("/modules"))s.add(n);
        return s;
    }
    static byte[] read(ImageReader r,String n) throws Exception {
        var l=r.findLocation(n);if(l==null)throw new AssertionError(n);return r.getResource(l);
    }
    public static void main(String[] args) throws Exception {
        Path loader=Path.of(args[2]),logging=Path.of(args[3]);int preserved=0,changed=0,metadata=0,added=0;
        try(ImageReader image=ImageReader.open(Path.of(args[0]));ImageReader old=ImageReader.open(Path.of(args[1]));ZipFile jmod=new ZipFile(args[4])) {
            Set<String> current=entries(image),prior=entries(old);
            if(!Set.of(image.getModuleNames()).equals(MODULES)||!Set.of(old.getModuleNames()).equals(OLD)||!current.containsAll(prior))throw new AssertionError("module/resource sets");
            for(String n:prior) {
                byte[] b=read(image,n);String local=n.startsWith("/java.base/")?n.substring(11):"";
                if(FAMILY.contains(local)) {
                    if(!Arrays.equals(b,Files.readAllBytes(loader.resolve(local))))throw new AssertionError("loader bytes");
                    if(!Arrays.equals(b,read(old,n)))changed++;
                } else if(METADATA.contains(n)) {
                    if((((b[6]&255)<<8)|(b[7]&255))!=52)throw new AssertionError("metadata version");metadata++;
                } else { if(!Arrays.equals(b,read(old,n)))throw new AssertionError("changed old resource "+n);preserved++; }
            }
            Set<String> expected=new TreeSet<>();
            try(var files=Files.walk(logging)) {
                for(Path p:files.filter(Files::isRegularFile).toList())expected.add("/java.logging/"+logging.relativize(p).toString().replace('\\','/'));
            }
            Set<String> delta=new TreeSet<>(current);delta.removeAll(prior);
            if(!delta.equals(expected))throw new AssertionError("new logging resources");
            for(String n:delta) {
                byte[] actual=read(image,n),source=Files.readAllBytes(logging.resolve(n.substring(14)));
                if(n.equals("/java.logging/module-info.class")) {
                    byte[] descriptor=jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                    ModuleDescriptor a=ModuleDescriptor.read(ByteBuffer.wrap(actual)),b=ModuleDescriptor.read(ByteBuffer.wrap(source));
                    if(!Arrays.equals(actual,descriptor)||!a.name().equals(b.name())||!a.requires().equals(b.requires())||!a.exports().equals(b.exports())||!a.opens().equals(b.opens())||!a.uses().equals(b.uses())||!a.provides().equals(b.provides())||!a.name().equals("java.logging")||!a.rawVersion().orElse("").equals("17.0.20"))throw new AssertionError("logging jmod/source descriptor");
                } else if(!Arrays.equals(actual,source))throw new AssertionError("logging bytes "+n);
                added++;
            }
        }
        if(changed==0||metadata!=2||preserved<6900||added==0)throw new AssertionError("audit coverage");
        Class<?> map=Class.forName("jdk.internal.module.ModuleLoaderMap",true,new Loader(loader));
        if(!map.getMethod("bootModules").invoke(null).equals(MODULES)||!map.getMethod("platformModules").invoke(null).equals(Set.of()))throw new AssertionError("loader sets");
        Configuration config=Configuration.empty().resolve(ModuleFinder.ofSystem(),ModuleFinder.of(),MODULES);
        Method method=map.getDeclaredMethod("mappingFunction",Configuration.class);method.setAccessible(true);
        @SuppressWarnings("unchecked") Function<String,ClassLoader> mapping=(Function<String,ClassLoader>)method.invoke(null,config);
        for(String name:MODULES)if(mapping.apply(name)!=null)throw new AssertionError("non-bootstrap "+name);
        System.out.println("{\"status\":\"passed\",\"preservedResources\":"+preserved+",\"changedLoaderClasses\":"+changed+",\"jlinkMetadataClasses\":"+metadata+",\"addedLoggingClasses\":"+added+",\"actualMappingChecks\":6}");
    }
}
