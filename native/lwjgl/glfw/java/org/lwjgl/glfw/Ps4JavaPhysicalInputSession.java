package org.lwjgl.glfw;
import java.io.File;
import static org.lwjgl.glfw.GLFW.*;
/** Bounded real Java callback probe. A timeout returns partial diagnostic bits. */
public final class Ps4JavaPhysicalInputSession {
    private static void require(boolean ok,String name){if(!ok)throw new AssertionError(name);}
    private static int worker(String jar)throws Exception {
        require(Ps4JavaPhysicalInputSession.class.getClassLoader()==ClassLoader.getSystemClassLoader() &&
            Ps4JavaPhysicalInputSession.class.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"input class origin");
        int mask=0;long window=0;boolean initialized=false,attempted=false;
        GLFWKeyCallback key=null;GLFWCharCallback text=null;GLFWCursorPosCallback cursor=null;
        GLFWMouseButtonCallback button=null;GLFWScrollCallback scroll=null;
        int[] counts=new int[7];boolean[] finish={false};
        try {
            glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);require(glfwInit(),"input GLFW init");initialized=true;
            attempted=true;require(Ps4JavaPhysicalInput.installHooks()==0,"input native source install");
            glfwWindowHint(GLFW_CLIENT_API,GLFW_NO_API);window=glfwCreateWindow(1280,720,"PS4 Java physical input",0,0);require(window!=0,"input window");
            key=GLFWKeyCallback.create((w,k,scan,action,mods)->{counts[0]++;if(action==GLFW_PRESS){
                if(k==GLFW_KEY_W)counts[1]|=1;if(k==GLFW_KEY_A)counts[1]|=2;if(k==GLFW_KEY_S)counts[1]|=4;if(k==GLFW_KEY_D)counts[1]|=8;
                if(k==GLFW_KEY_ESCAPE)finish[0]=true;}});
            text=GLFWCharCallback.create((w,cp)->{if(cp>=32 && cp<=0x10ffff)counts[2]++;});
            cursor=GLFWCursorPosCallback.create((w,x,y)->{counts[3]++;});
            button=GLFWMouseButtonCallback.create((w,b,action,mods)->{counts[4]++;if(action==GLFW_PRESS && b>=0 && b<2)counts[5]|=1<<b;});
            scroll=GLFWScrollCallback.create((w,x,y)->{if(x!=0 || y!=0)counts[6]++;});
            glfwSetKeyCallback(window,key);glfwSetCharCallback(window,text);glfwSetCursorPosCallback(window,cursor);
            glfwSetMouseButtonCallback(window,button);glfwSetScrollCallback(window,scroll);
            mask=1;
            long millis=Long.getLong("ps4java.inputProbeMillis",30000L);require(millis>=100 && millis<=30000,"bounded input duration");
            long deadline=System.nanoTime()+millis*1000000L;
            do {
                glfwPollEvents();if(counts[1]==15)mask|=2;if(counts[2]>0)mask|=4;if(counts[3]>0)mask|=8;
                if(counts[5]==3)mask|=16;if(counts[6]>0)mask|=32;
                if(glfwJoystickIsGamepad(GLFW_JOYSTICK_1)){try(GLFWGamepadState state=GLFWGamepadState.calloc()){
                    if(glfwGetGamepadState(GLFW_JOYSTICK_1,state))mask|=64;}}
                if(mask==127 || finish[0])break;Thread.sleep(10);
            }while(System.nanoTime()<deadline);
            require(Ps4JavaPhysicalInput.metric(-1)<0,"invalid metric rejected");
        } finally {
            if(window!=0){glfwSetKeyCallback(window,(GLFWKeyCallbackI)null);glfwSetCharCallback(window,(GLFWCharCallbackI)null);
                glfwSetCursorPosCallback(window,(GLFWCursorPosCallbackI)null);glfwSetMouseButtonCallback(window,(GLFWMouseButtonCallbackI)null);glfwSetScrollCallback(window,(GLFWScrollCallbackI)null);}
            if(initialized){if(window!=0)glfwDestroyWindow(window);glfwTerminate();}
            int close=attempted?Ps4JavaPhysicalInput.closeDevices():-1;
            if(scroll!=null)scroll.free();if(button!=null)button.free();if(cursor!=null)cursor.free();if(text!=null)text.free();if(key!=null)key.free();
            if(close==0)mask|=128;
        }
        return mask;
    }
    public static int run(String jar)throws Exception {
        int[] value={-1};Throwable[] failure={null};
        Thread thread=new Thread(()->{try{value[0]=worker(jar);}catch(Throwable e){failure[0]=e;}},"PS4-Java-USB");
        thread.start();thread.join();
        if(failure[0] instanceof Error)throw (Error)failure[0];if(failure[0] instanceof Exception)throw (Exception)failure[0];
        require(failure[0]==null && value[0]>=0 && value[0]<=255,"bounded input result");return value[0];
    }
}
