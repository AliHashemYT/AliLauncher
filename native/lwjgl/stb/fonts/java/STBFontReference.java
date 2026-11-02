import org.lwjgl.stb.fonts.Ps4JavaSTBFontSession;

/** Desktop entry point; keeps the candidate worker independent of the existing 255 probe. */
public final class STBFontReference {
    public static void main(String[] args)throws Exception {
        String mode=args[1];boolean negative=!"success".equals(mode);int total=0;
        for(int i=0;i<(negative?1:2);++i){
            try{
                int result=Ps4JavaSTBFontSession.run(args[0]);
                if(negative||result!=511)throw new AssertionError("unexpected complete font result");
                total+=Ps4JavaSTBFontSession.checks();
                System.out.println("STB_FONT_WORKER_PASS result="+result+" checks="+Ps4JavaSTBFontSession.checks()+
                    " bitmapAllocations="+Ps4JavaSTBFontSession.bitmapAllocations()+" bitmapFrees="+Ps4JavaSTBFontSession.bitmapFrees()+
                    " packBegins="+Ps4JavaSTBFontSession.packBegins()+" packEnds="+Ps4JavaSTBFontSession.packEnds()+
                    " atlasSha256="+Ps4JavaSTBFontSession.atlasSha256()+" glyphSha256="+Ps4JavaSTBFontSession.glyphSha256());
            }catch(AssertionError|UnsatisfiedLinkError expected){
                if(!negative||"unexpected complete font result".equals(expected.getMessage()))throw expected;
                if("corrupt".equals(mode)&&!"trusted font SHA-256 gate".equals(expected.getMessage()))throw expected;
                if("wrongorigin".equals(mode)&&(expected.getMessage()==null||!expected.getMessage().startsWith("font class origin:")))throw expected;
                if("missingnative".equals(mode)&&!(expected instanceof UnsatisfiedLinkError))throw expected;
                System.out.println("STB_FONT_REFERENCE_REJECT "+mode+" type="+expected.getClass().getName()+" reason="+expected.getMessage());
            }
        }
        System.out.println("STB_FONT_REFERENCE_PASS "+mode+" result="+(negative?0:511)+" checks="+total);
    }
}
