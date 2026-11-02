from pathlib import Path
HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 out=HERE/'v2';assert not out.exists();out.mkdir()
 t=(HERE/'WorldPerformanceObserver.java').read_text(encoding='utf-8')
 t=edit(t,'    private boolean stopScheduled;','    private boolean stopScheduled, demoRequested;')
 marker='    /** Called from the existing observer, not from rendering or chunk-generation loops. */'
 addition='''    /** Uses the ORIGINAL demo button only in the isolated diagnostic mode. */
    public boolean openDemoWorld(Object client,Object observedScreen) {
        if(!policy.diagnostic()||demoRequested||observedScreen==null||!observedScreen.getClass().getName().equals("euw"))return false;
        demoRequested=true;
        out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC original_demo_button_request_queued");out.flush();
        try {
            Method execute=client.getClass().getMethod("execute",Runnable.class);
            execute.invoke(client,(Runnable)()->{try {
                Object actual=client.getClass().getField("z").get(client);
                if(actual==null||!actual.getClass().getName().equals("euw")){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC screen_changed_before_request");return;}
                Class<?> base=actual.getClass();while(base!=null&&!base.getName().equals("euq"))base=base.getSuperclass();
                if(base==null)throw new ReflectiveOperationException("Original Screen base missing");
                Field width=base.getDeclaredField("g"),height=base.getDeclaredField("h");width.setAccessible(true);height.setAccessible(true);
                double x=width.getInt(actual)/2.0,y=height.getInt(actual)/4+58;
                Object accepted=actual.getClass().getMethod("a",double.class,double.class,int.class).invoke(actual,x,y,0);
                out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC original_demo_button_returned_"+String.valueOf(accepted));out.flush();
            }catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC demo_button_failed_"+failure.getClass().getName());out.flush();}});
            return true;
        }catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC demo_request_schedule_failed_"+failure.getClass().getName());out.flush();return false;}
    }
'''
 t=edit(t,marker,addition+marker);(out/'WorldPerformanceObserver.java').write_text(t,encoding='utf-8')
 t=(HERE/'RealMinecraftStart.java').read_text(encoding='utf-8')
 t=edit(t,'                        event("interactive_title_kept_open_until_original_game_quit", 0);','                        if(System.getProperty("ps4java.launch.mode","interactive").equals("world-diagnostic"))performance.openDemoWorld(client,current);\n                        else event("interactive_title_kept_open_until_original_game_quit", 0);')
 (out/'RealMinecraftStart.java').write_text(t,encoding='utf-8')
 t=(HERE/'WorldObserverReference.java').read_text(encoding='utf-8').replace('public int stops;','public int stops;public Object z;')
 t=edit(t,'        ByteArrayOutputStream bytes=', '''        Object title=Class.forName("euw").getConstructor().newInstance();
        ByteArrayOutputStream bytes=''')
 marker='            check(!bytes.toString("UTF-8").contains("NaN"));'
 extra='''            Object oldScreen=screen;client.z=title;
            observer=new WorldPerformanceObserver(0,"interactive",30,output);check(!observer.openDemoWorld(client,title));
            observer=new WorldPerformanceObserver(0,"world-diagnostic",30,output);check(observer.openDemoWorld(client,title));check(!observer.openDemoWorld(client,title));
            check(Class.forName("euw").getField("clicks").getInt(title)==1);
            check(Class.forName("euw").getField("x").getDouble(title)==320.0);check(Class.forName("euw").getField("y").getDouble(title)==148.0);
            check(bytes.toString("UTF-8").contains("original_demo_button_returned_true"));
            observer=new WorldPerformanceObserver(0,"world-diagnostic",30,output);client.z=oldScreen;check(observer.openDemoWorld(client,title));check(bytes.toString("UTF-8").contains("screen_changed_before_request"));
'''
 t=edit(t,marker,extra+marker);(out/'WorldObserverReference.java').write_text(t,encoding='utf-8')
 (out/'euq.java').write_text('public class euq {protected int g=640,h=360;}\n',encoding='utf-8')
 (out/'euw.java').write_text('public final class euw extends euq {public int clicks;public double x,y;public boolean a(double x,double y,int button){this.x=x;this.y=y;++clicks;return button==0;}}\n',encoding='utf-8')
 print(out)
if __name__=='__main__':main()
