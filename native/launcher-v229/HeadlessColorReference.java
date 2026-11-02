import java.awt.Color;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
/** Exact pure-color API outputs used by OpenGL mod menus; no AWT window/codec claim. */
public final class HeadlessColorReference {
 static MessageDigest digest;
 static void out(Object x){digest.update((x+"\n").getBytes(StandardCharsets.UTF_8));}
 static void reject(Runnable r){try{r.run();throw new AssertionError("Invalid color accepted");}catch(IllegalArgumentException expected){out("rejected");}}
 public static void main(String[] args)throws Exception{
  digest=MessageDigest.getInstance("SHA-256");
  if(args.length>0){byte[] data;try(var in=Color.class.getResourceAsStream("Color.class")){data=in.readAllBytes();}
   String sha=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));if(!sha.equals(args[0]))throw new AssertionError("Host Color substituted");}
  Random random=new Random(0x201c010L);
  for(int n=0;n<20000;n++){
   int value=random.nextInt();Color c=new Color(value,true),rgb=new Color(value);
   out(c.getRGB());out(c.getRed());out(c.getGreen());out(c.getBlue());out(c.getAlpha());out(c.getTransparency());out(c.hashCode());out(c.equals(new Color(value,true)));out(rgb.getRGB());
   out(c.brighter().getRGB());out(c.darker().getRGB());out(Arrays.toString(c.getRGBComponents(null)));out(Arrays.toString(c.getRGBColorComponents(null)));out(Arrays.toString(c.getComponents(null)));out(Arrays.toString(c.getColorComponents(null)));
   float[] hsb=Color.RGBtoHSB(c.getRed(),c.getGreen(),c.getBlue(),null);out(Arrays.toString(hsb));out(Color.HSBtoRGB(hsb[0],hsb[1],hsb[2]));
   float f=random.nextFloat();out(new Color(c.getRed(),c.getGreen(),c.getBlue(),c.getAlpha()).getRGB());out(new Color(f,f/2,f/4,f).getRGB());out(Color.getHSBColor(f,f,f).getRGB());
  }
  for(String v:new String[]{"#abcdef","0x123456","01234567","-1","16777215"})out(Color.decode(v).getRGB());
  for(Color c:new Color[]{Color.BLACK,Color.WHITE,Color.RED,Color.GREEN,Color.BLUE,Color.CYAN,Color.MAGENTA,Color.YELLOW,Color.ORANGE,Color.PINK,Color.GRAY,Color.LIGHT_GRAY,Color.DARK_GRAY})out(c.getRGB());
  reject(()->new Color(-1,0,0));reject(()->new Color(0,256,0));reject(()->new Color(0,0,0,256));reject(()->new Color(-0.1f,0,0));reject(()->new Color(0,1.1f,0));reject(()->new Color(0,0,0,1.1f));
  System.setProperty("orbis.test.color","0x123abc");out(Color.getColor("orbis.test.color").getRGB());out(Color.getColor("missing",Color.RED).getRGB());
  System.out.println("COLOR_MATH_PASS vectors=20000 sha256="+HexFormat.of().formatHex(digest.digest())+" physicalPs4=false");
 }
}
