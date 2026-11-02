package org.ps4java.game;
import org.ps4java.launch.FabricNames;

import com.mojang.serialization.*;
import com.mojang.datafixers.util.Pair;
import java.lang.reflect.Method;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

/** Game-loader-only, bounded memoization of immutable vanilla BlockState decode results. */
public final class PaletteCodecCache<A> implements Codec<A> {
    private static final int LIMIT=2048;
    private final Codec<A> original;
    private final ConcurrentHashMap<Object,Entry<A>> entries=new ConcurrentHashMap<>();
    private final AtomicInteger budget=new AtomicInteger();
    private final AtomicLong hits=new AtomicLong(),misses=new AtomicLong(),bypassed=new AtomicLong(),errors=new AtomicLong();
    private volatile Method copy;
    private static volatile PaletteCodecCache<?> installed;
    private static final class Entry<A>{final A value;final Lifecycle lifecycle;Entry(A v,Lifecycle l){value=v;lifecycle=l;}}
    private PaletteCodecCache(Codec<A> source){original=source;}
    public static <A> Codec<A> wrap(Codec<A> source){
        if(!Boolean.parseBoolean(System.getProperty("ps4java.palette.cache","true")))return source;
        PaletteCodecCache<A> value=new PaletteCodecCache<>(source);installed=value;
        System.out.println("PALETTE_CACHE installed immutable_BlockState_only capacity="+LIMIT);return value;
    }
    @Override public <T> DataResult<Pair<A,T>> decode(DynamicOps<T> ops,T input){
        // Never apply NBT assumptions to RegistryOps, JsonOps, malformed non-compounds or custom ops.
        if(input==null||!FabricNames.name(input).equals("qr")||!FabricNames.name(ops).equals("rc")){bypassed.incrementAndGet();return original.decode(ops,input);}
        Entry<A> hit=entries.get(input);
        if(hit!=null){hits.incrementAndGet();return DataResult.success(Pair.of(hit.value,input),hit.lifecycle);}
        misses.incrementAndGet();DataResult<Pair<A,T>> result=original.decode(ops,input);
        Optional<Pair<A,T>> value=result.result();
        // Cache only full success with the exact original input as remainder; preserve every error/partial result.
        if(result.error().isPresent()||value.isEmpty()||value.get().getSecond()!=input){bypassed.incrementAndGet();return result;}
        if(budget.incrementAndGet()>LIMIT){budget.decrementAndGet();return result;}
        boolean retained=false;
        try {
            Method method=copy;if(method==null)copy=method=FabricNames.getMethod(input.getClass(),"h");
            Object key=method.invoke(input); // Deep copy: never retain mutable chunk-owned NBT as a map key.
            if(key==input||!key.equals(input)){errors.incrementAndGet();return result;}
            Entry<A> entry=new Entry<>(value.get().getFirst(),result.lifecycle());
            retained=entries.putIfAbsent(key,entry)==null;
        }catch(ReflectiveOperationException|RuntimeException unavailable){errors.incrementAndGet();}
        finally {if(!retained)budget.decrementAndGet();}
        return result;
    }
    @Override public <T> DataResult<T> encode(A value,DynamicOps<T> ops,T prefix){return original.encode(value,ops,prefix);}
    @Override public String toString(){return original.toString();}
    public static String snapshot(){PaletteCodecCache<?> c=installed;return c==null?"{\"installed\":false}":"{\"installed\":true,\"entries\":"+c.entries.size()+",\"capacity\":"+LIMIT+",\"hits\":"+c.hits.get()+",\"misses\":"+c.misses.get()+",\"bypassed\":"+c.bypassed.get()+",\"observerErrors\":"+c.errors.get()+",\"sharesMutableContainers\":false}";}
    public static Codec<?> originalForReference(){return installed==null?null:installed.original;}
}
