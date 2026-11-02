package org.ps4java.launch;
import java.io.*;
import java.lang.reflect.*;
import java.util.concurrent.*;
public final class WorldObserverReference {
    static int checks;
    static void check(boolean value){if(!value)throw new AssertionError("check "+checks);++checks;}
    public static final class Client {public int stops;public Object z;public void execute(Runnable work){work.run();}public void p(){++stops;}}
    public static void main(String[] args)throws Exception {
        for(String mode:new String[]{"interactive","diagnostic"}) {
            WorldDiagnosticPolicy p=new WorldDiagnosticPolicy(mode,30,20,30);
            for(long seconds:new long[]{0,29,30,31,60,600,3600,86400})check(p.observe(seconds*1_000_000_000L,true,false)==WorldDiagnosticPolicy.Action.NONE);
            check(!p.started()&&!p.requestedStop());
        }
        WorldDiagnosticPolicy p=new WorldDiagnosticPolicy("world-diagnostic",30,20,30);
        check(p.observe(0,false,false)==WorldDiagnosticPolicy.Action.NONE);
        check(!p.started());check(p.observe(5_000_000_000L,true,false)==WorldDiagnosticPolicy.Action.NONE);
        check(p.observe(34_999_999_999L,true,false)==WorldDiagnosticPolicy.Action.NONE);
        check(p.observe(35_000_000_000L,true,false)==WorldDiagnosticPolicy.Action.REQUEST_NORMAL_STOP);
        check(p.observe(35_000_000_001L,true,false)==WorldDiagnosticPolicy.Action.NONE);
        check(p.observe(64_999_999_999L,true,false)==WorldDiagnosticPolicy.Action.NONE);
        check(p.observe(65_000_000_000L,true,false)==WorldDiagnosticPolicy.Action.REPORT_STOP_NOT_COMPLETED);
        check(p.observe(100_000_000_000L,true,false)==WorldDiagnosticPolicy.Action.NONE);
        p=new WorldDiagnosticPolicy("world-diagnostic",600,20,30);
        check(p.observe(0,true,false)==WorldDiagnosticPolicy.Action.NONE);check(p.observe(1_000_000_000L,false,true)==WorldDiagnosticPolicy.Action.NONE);
        check(p.observe(20_999_999_999L,false,true)==WorldDiagnosticPolicy.Action.NONE);check(p.observe(21_000_000_000L,false,true)==WorldDiagnosticPolicy.Action.REQUEST_NORMAL_STOP);
        for(int[] bad:new int[][]{{29,20,30},{601,20,30},{30,-1,30},{30,61,30},{30,20,0},{30,20,121}}){try{new WorldDiagnosticPolicy("world-diagnostic",bad[0],bad[1],bad[2]);throw new AssertionError();}catch(IllegalArgumentException good){++checks;}}
        Object screen=Class.forName("eub").getConstructor().newInstance();String progress=WorldPerformanceObserver.progress(screen);
        check(progress.contains("\"percent\":23"));check(progress.contains("\"fullChunks\":104"));check(progress.contains("\"targetChunks\":441"));check(progress.contains("\"statusEntries\":2"));check(progress.contains("\"active\":true"));check(WorldPerformanceObserver.progress(null).equals("null"));
        Object title=Class.forName("euw").getConstructor().newInstance();
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();PrintStream output=new PrintStream(bytes,true,"UTF-8");Client client=new Client();
        CountDownLatch ready=new CountDownLatch(1),finish=new CountDownLatch(1);Thread server=new Thread(()->{ready.countDown();try{finish.await();}catch(InterruptedException stop){}} ,"Server thread");server.start();ready.await();
        try {
            WorldPerformanceObserver observer=new WorldPerformanceObserver(0,"interactive",30,output);
            observer.observe(client,screen,false,1);observer.observe(client,screen,false,100_000_000_001L);
            check(client.stops==0&&!observer.stopScheduled());String text=bytes.toString("UTF-8");check(text.contains("REAL_MINECRAFT_WORLD_METRIC"));check(text.contains("\"name\":\"Server thread\""));check(text.contains("\"state\":\"WAITING\""));
            observer=new WorldPerformanceObserver(0,"world-diagnostic",30,output);observer.observe(client,screen,false,0);observer.observe(client,screen,false,30_000_000_000L);
            check(client.stops==1&&observer.stopScheduled());observer.observe(client,screen,false,31_000_000_000L);check(client.stops==1);
            Object oldScreen=screen;client.z=title;
            observer=new WorldPerformanceObserver(0,"interactive",30,output);check(!observer.openDemoWorld(client,title));
            observer=new WorldPerformanceObserver(0,"world-diagnostic",30,output);check(observer.openDemoWorld(client,title));check(!observer.openDemoWorld(client,title));
            check(Class.forName("euw").getField("clicks").getInt(title)==1);
            check(Class.forName("euw").getField("x").getDouble(title)==320.0);check(Class.forName("euw").getField("y").getDouble(title)==148.0);
            check(bytes.toString("UTF-8").contains("original_demo_button_returned_true"));
            observer=new WorldPerformanceObserver(0,"world-diagnostic",30,output);client.z=oldScreen;check(observer.openDemoWorld(client,title));check(bytes.toString("UTF-8").contains("screen_changed_before_request"));
            check(!bytes.toString("UTF-8").contains("NaN"));
        }finally{finish.countDown();server.join(3000);}
        System.out.println("WORLD_OBSERVER_REFERENCE {\"checks\":"+checks+",\"boundedDiagnosticPolicy\":true,\"interactiveNeverTimedOut\":true,\"fixtureOnly\":true}");
    }
}
