package org.ps4java.services;

import java.io.IOException;
import java.util.*;

/** Small strict JSON codec, deliberately independent of desktop HTTP and game libraries. */
public final class Json {
    private Json() {}
    public static Object parse(String input) throws IOException {
        if (input.length() > 8 * 1024 * 1024) throw new IOException("JSON size limit");
        Parser p = new Parser(input); Object v = p.value(0); p.space();
        if (p.i != input.length()) throw new IOException("Trailing JSON input"); return v;
    }
    public static Map<String,Object> object(Object value) throws IOException {
        if (!(value instanceof Map)) throw new IOException("Expected JSON object");
        @SuppressWarnings("unchecked") Map<String,Object> r=(Map<String,Object>)value; return r;
    }
    public static List<Object> array(Object value) throws IOException {
        if (!(value instanceof List)) throw new IOException("Expected JSON array");
        @SuppressWarnings("unchecked") List<Object> r=(List<Object>)value; return r;
    }
    public static Map<String,Object> map(Object... pairs) {
        Map<String,Object> r=new LinkedHashMap<>();
        for(int i=0;i<pairs.length;i+=2)r.put((String)pairs[i],pairs[i+1]);return r;
    }
    public static String string(Object v)throws IOException {if(!(v instanceof String))throw new IOException("Expected JSON string");return (String)v;}
    public static String text(Map<String,Object> m,String key,String fallback)throws IOException {Object v=m.get(key);return v==null?fallback:string(v);}
    public static long number(Map<String,Object> m,String key,long fallback)throws IOException {Object v=m.get(key);if(v==null)return fallback;if(!(v instanceof Long)&&!(v instanceof Integer)&&!(v instanceof Short)&&!(v instanceof Byte))throw new IOException("Expected integer");return ((Number)v).longValue();}
    public static boolean flag(Map<String,Object> m,String key,boolean fallback)throws IOException {Object v=m.get(key);if(v==null)return fallback;if(!(v instanceof Boolean))throw new IOException("Expected boolean");return ((Boolean)v).booleanValue();}
    public static String encode(Object value) {
        StringBuilder b=new StringBuilder();write(b,value);return b.toString();
    }
    private static void write(StringBuilder b,Object v){
        if(v==null){b.append("null");return;}if(v instanceof Boolean||v instanceof Number){b.append(v);return;}
        if(v instanceof Map){b.append('{');boolean first=true;for(Object entry:((Map<?,?>)v).entrySet()){Map.Entry<?,?> e=(Map.Entry<?,?>)entry;if(!first)b.append(',');first=false;write(b,String.valueOf(e.getKey()));b.append(':');write(b,e.getValue());}b.append('}');return;}
        if(v instanceof Collection){b.append('[');boolean first=true;for(Object e:(Collection<?>)v){if(!first)b.append(',');first=false;write(b,e);}b.append(']');return;}
        if(!(v instanceof String))throw new IllegalArgumentException("JSON value type");b.append('"');String s=(String)v;
        for(int i=0;i<s.length();i++){char c=s.charAt(i);switch(c){case '"':b.append("\\\"");break;case '\\':b.append("\\\\");break;case '\b':b.append("\\b");break;case '\f':b.append("\\f");break;case '\n':b.append("\\n");break;case '\r':b.append("\\r");break;case '\t':b.append("\\t");break;default:if(c<32)b.append(String.format(Locale.ROOT,"\\u%04x",(int)c));else b.append(c);}}b.append('"');
    }
    private static final class Parser{
        final String s;int i,items;Parser(String s){this.s=s;}
        IOException bad(){return new IOException("Invalid JSON at byte "+i);}
        void space(){while(i<s.length()&&" \r\n\t".indexOf(s.charAt(i))>=0)i++;}
        Object value(int depth)throws IOException{
            if(depth>48||++items>200000)throw bad();space();if(i>=s.length())throw bad();char c=s.charAt(i);
            if(c=='"')return str();if(c=='{'){i++;Map<String,Object> m=new LinkedHashMap<>();space();if(take('}'))return m;for(;;){space();if(i>=s.length()||s.charAt(i)!='"')throw bad();String k=str();space();if(!take(':')||m.containsKey(k))throw bad();m.put(k,value(depth+1));space();if(take('}'))return m;if(!take(','))throw bad();}}
            if(c=='['){i++;List<Object>a=new ArrayList<>();space();if(take(']'))return a;for(;;){a.add(value(depth+1));space();if(take(']'))return a;if(!take(','))throw bad();}}
            for(String x:new String[]{"true","false","null"})if(s.startsWith(x,i)){i+=x.length();return x.equals("null")?null:Boolean.valueOf(x);}
            int start=i;if(take('-')&&i>=s.length())throw bad();if(take('0')){if(i<s.length()&&Character.isDigit(s.charAt(i)))throw bad();}else{if(i>=s.length()||s.charAt(i)<'1'||s.charAt(i)>'9')throw bad();while(i<s.length()&&Character.isDigit(s.charAt(i)))i++;}
            boolean fraction=false;if(take('.')){fraction=true;int n=i;while(i<s.length()&&Character.isDigit(s.charAt(i)))i++;if(n==i)throw bad();}if(i<s.length()&&(s.charAt(i)=='e'||s.charAt(i)=='E')){fraction=true;i++;if(i<s.length()&&(s.charAt(i)=='+'||s.charAt(i)=='-'))i++;int n=i;while(i<s.length()&&Character.isDigit(s.charAt(i)))i++;if(n==i)throw bad();}
            try{if(fraction){double d=Double.parseDouble(s.substring(start,i));if(!Double.isFinite(d))throw bad();return Double.valueOf(d);}return Long.valueOf(s.substring(start,i));}catch(NumberFormatException e){throw bad();}
        }
        boolean take(char c){if(i<s.length()&&s.charAt(i)==c){i++;return true;}return false;}
        String str()throws IOException{
            if(!take('"'))throw bad();StringBuilder b=new StringBuilder();while(i<s.length()){char c=s.charAt(i++);if(c=='"')return b.toString();if(c<32)throw bad();if(c=='\\'){if(i>=s.length())throw bad();c=s.charAt(i++);switch(c){case '"':case '\\':case '/':break;case 'b':c='\b';break;case 'f':c='\f';break;case 'n':c='\n';break;case 'r':c='\r';break;case 't':c='\t';break;case 'u':if(i+4>s.length())throw bad();try{c=(char)Integer.parseInt(s.substring(i,i+4),16);}catch(NumberFormatException e){throw bad();}i+=4;break;default:throw bad();}}b.append(c);if(b.length()>1048576)throw bad();}throw bad();
        }
    }
}
