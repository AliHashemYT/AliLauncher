import java.lang.module.*;
import java.lang.reflect.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.Function;
import java.util.zip.ZipFile;
import jdk.internal.jimage.ImageReader;

/** Every old resource and every new XML/beans byte is accounted for. */
class ImageAudit {
    static final Set<String> MODULES=Set.of("java.base","java.logging","java.management","java.xml","java.desktop","jdk.unsupported");
    static final Set<String> OLD=Set.of("java.base","java.logging","java.management","jdk.unsupported");
    static final String P="jdk/internal/module/ModuleLoaderMap";
    static final Set<String> FAMILY=Set.of(P+".class",P+"$Mapper.class",P+"$Modules.class");
    static final Set<String> METADATA=Set.of("/java.base/jdk/internal/module/SystemModulesMap.class","/java.base/jdk/internal/module/SystemModules$all.class");
    static byte[] read(ImageReader r,String n) throws Exception { var l=r.findLocation(n);if(l==null)throw new AssertionError(n);return r.getResource(l); }
    static Set<String> entries(ImageReader r) {
        Set<String> s=new TreeSet<>();for(String n:r.getEntryNames())if(!n.startsWith("/packages")&&!n.startsWith("/modules"))s.add(n);return s;
    }
    static class Loader extends ClassLoader {
        final Path root;Loader(Path p){root=p;}
        protected Class<?> loadClass(String n,boolean resolve) throws ClassNotFoundException {
            if(!n.startsWith("jdk.internal.module.ModuleLoaderMap"))return super.loadClass(n,resolve);
            synchronized(getClassLoadingLock(n)) {Class<?> c=findLoadedClass(n);if(c==null)try{byte[] b=Files.readAllBytes(root.resolve(n.replace('.','/')+".class"));c=defineClass(n,b,0,b.length);}catch(Exception e){throw new ClassNotFoundException(n,e);}if(resolve)resolveClass(c);return c;}
        }
    }
    public static void main(String[] a) throws Exception {
        int preserved=0,changed=0,metadata=0,added=0;
        try(ImageReader image=ImageReader.open(Path.of(a[0]));ImageReader old=ImageReader.open(Path.of(a[1]))) {
            Set<String> current=entries(image),prior=entries(old);
            if(!Set.of(image.getModuleNames()).equals(MODULES)||!Set.of(old.getModuleNames()).equals(OLD)||!current.containsAll(prior))throw new AssertionError("module/resource sets");
            for(String n:prior) {
                String local=n.startsWith("/java.base/")?n.substring(11):"";byte[] b=read(image,n);
                if(FAMILY.contains(local)){if(!Arrays.equals(b,Files.readAllBytes(Path.of(a[2]).resolve(local))))throw new AssertionError("loader bytes");if(!Arrays.equals(b,read(old,n)))++changed;}
                else if(METADATA.contains(n)){if(ByteBuffer.wrap(b).getShort(6)!=52)throw new AssertionError("metadata version");++metadata;}
                else{if(!Arrays.equals(b,read(old,n)))throw new AssertionError("changed old resource "+n);++preserved;}
            }
            Set<String> expected=new TreeSet<>();
            for(int i=0;i<2;++i){String module=i==0?"java.xml":"java.desktop";Path classes=Path.of(a[3+i*2]);try(var walk=Files.walk(classes);ZipFile jmod=new ZipFile(a[4+i*2])){
                for(Path p:walk.filter(Files::isRegularFile).toList()) {
                    String local=classes.relativize(p).toString().replace('\\','/'),name="/"+module+"/"+local;expected.add(name);
                    byte[] actual=read(image,name),source=Files.readAllBytes(p);
                    if(local.equals("module-info.class")){
                        byte[] descriptor=jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                        ModuleDescriptor x=ModuleDescriptor.read(ByteBuffer.wrap(actual)),y=ModuleDescriptor.read(ByteBuffer.wrap(source));
                        if(!Arrays.equals(actual,descriptor)||!x.name().equals(module)||!x.requires().equals(y.requires())||!x.exports().equals(y.exports())||!x.opens().equals(y.opens())||!x.uses().equals(y.uses())||!x.provides().equals(y.provides())||!x.rawVersion().orElse("").equals("17.0.20"))throw new AssertionError("descriptor "+module);
                    }else if(!Arrays.equals(actual,source))throw new AssertionError("new bytes "+name);
                    ++added;
                }
            }}
            Set<String> delta=new TreeSet<>(current);delta.removeAll(prior);if(!delta.equals(expected))throw new AssertionError("new resource set");
        }
        if(preserved!=6985||changed!=2||metadata!=2||added<2000)throw new AssertionError("coverage");
        Class<?> map=Class.forName("jdk.internal.module.ModuleLoaderMap",true,new Loader(Path.of(a[2])));
        if(!map.getMethod("bootModules").invoke(null).equals(MODULES)||!map.getMethod("platformModules").invoke(null).equals(Set.of()))throw new AssertionError("loader sets");
        Configuration config=Configuration.empty().resolve(ModuleFinder.ofSystem(),ModuleFinder.of(),MODULES);Method m=map.getDeclaredMethod("mappingFunction",Configuration.class);m.setAccessible(true);
        @SuppressWarnings("unchecked") Function<String,ClassLoader> mapping=(Function<String,ClassLoader>)m.invoke(null,config);for(String n:MODULES)if(mapping.apply(n)!=null)throw new AssertionError("nonboot "+n);
        System.out.println("{\"status\":\"passed\",\"preservedResources\":"+preserved+",\"changedLoaderClasses\":"+changed+",\"jlinkMetadataClasses\":"+metadata+",\"addedResources\":"+added+",\"actualMappingChecks\":8}");
    }
}
