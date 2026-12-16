package org.ps4java.services;

import java.io.IOException;
import java.util.*;
import java.util.regex.Pattern;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.70: Fabric's own version rules ("~26.4-", ">=26.4 <26.5", "1.20.x"), so the launcher and Fabric Loader always
 * agree on what fits. The PC test compares this class with the real Fabric Loader. */
final class FabricRange {
    private static final Pattern PRERELEASE=Pattern.compile("|[-0-9A-Za-z]+(\\.[-0-9A-Za-z]+)*"),NUMBER=Pattern.compile("0|[1-9][0-9]*");
    private static final int ANY=Integer.MIN_VALUE;
    private FabricRange(){}

    static final class Version{
        String text;int[]part;String pre;
        Version(String text,boolean wildcards){
            this.text=text;String v=text;int cut=v.indexOf('+');if(cut>=0)v=v.substring(0,cut);
            cut=v.indexOf('-');String after=null;if(cut>=0){after=v.substring(cut+1);v=v.substring(0,cut);}
            if(after!=null&&!PRERELEASE.matcher(after).matches()||v.startsWith(".")||v.endsWith("."))return;
            String[]p=v.split("\\.");int[]n=new int[p.length];int first=-1;
            for(int i=0;i<p.length;i++){
                if(wildcards&&(p[i].equals("x")||p[i].equals("X")||p[i].equals("*"))){if(after!=null)return;n[i]=ANY;if(first<0)first=i;continue;}
                if(first>=0||!p[i].matches("\\+?[0-9]{1,10}"))return;
                long number=Long.parseLong(p[i]);if(number>Integer.MAX_VALUE)return;n[i]=(int)number;
            }
            if(first==0)return;if(first>0)n=Arrays.copyOf(n,first+1);
            part=n;pre=after;
        }
        boolean semantic(){return part!=null;}
        int at(int i){return i<part.length?part[i]:0;}
    }
    static int compare(Version a,Version b){
        for(int i=0;i<Math.max(a.part.length,b.part.length);i++){int c=Integer.compare(a.at(i),b.at(i));if(c!=0)return c;}
        if(a.pre==null&&b.pre==null)return 0;if(b.pre==null)return -1;if(a.pre==null)return 1;
        StringTokenizer x=new StringTokenizer(a.pre,"."),y=new StringTokenizer(b.pre,".");
        while(x.hasMoreTokens()||y.hasMoreTokens()){
            if(!x.hasMoreTokens())return -1;if(!y.hasMoreTokens())return 1;
            String p=x.nextToken(),q=y.nextToken();boolean m=NUMBER.matcher(p).matches(),n=NUMBER.matcher(q).matches();
            if(m&&n){int c=Integer.compare(p.length(),q.length());if(c!=0)return c;}else if(m)return -1;else if(n)return 1;
            int c=p.compareTo(q);if(c!=0)return c;
        }
        return 0;
    }
    /** Newer is positive. Versions that are not numbers are only equal or not comparable (0). */
    static int compare(String a,String b){Version x=new Version(a,false),y=new Version(b,false);return x.semantic()&&y.semantic()?compare(x,y):0;}

    /** A value of "depends" or "breaks": a text, or a list of texts of which one must fit. */
    static boolean fits(Object range,String version)throws IOException{
        if(range instanceof String)return one((String)range,new Version(version,false));
        if(!(range instanceof List))throw new IOException("Mod version range");
        List<Object>any=Json.array(range);if(any.isEmpty())return true;Version have=new Version(version,false);
        boolean fits=false;for(Object option:any)fits|=one(Json.string(option),have);return fits;
    }
    private static boolean one(String range,Version have)throws IOException{
        for(String term:range.split(" ")){
            term=term.trim();if(term.isEmpty()||term.equals("*"))continue;
            String op="=";for(String o:new String[]{">=","<=",">","<","=","~","^"})if(term.startsWith(o)){op=o;term=term.substring(o.length());break;}
            Version want=new Version(term,true);if(term.isEmpty())throw new IOException("Mod version range");
            if(want.semantic()&&want.part[want.part.length-1]==ANY){
                if(!op.equals("="))throw new IOException("Mod version range");
                op=want.part.length==2?"^":want.part.length==3?"~":"x";want.part=Arrays.copyOf(want.part,want.part.length-1);want.pre="";want.text=""; // "26.4.x" takes the test versions of 26.4 too
            }
            if(!want.semantic()||!have.semantic()){
                if(op.equals("<")||op.equals(">")){if(!want.semantic())throw new IOException("Mod version range");return false;}
                if(!want.text.equals(have.text))return false;continue;
            }
            int c=compare(have,want);boolean ok;
            switch(op){case ">=":ok=c>=0;break;case "<=":ok=c<=0;break;case ">":ok=c>0;break;case "<":ok=c<0;break;
                case "~":ok=c>=0&&have.at(0)==want.at(0)&&have.at(1)==want.at(1);break;case "^":ok=c>=0&&have.at(0)==want.at(0);break;
                case "x":Version next=new Version("0",false);next.part=want.part.clone();next.part[next.part.length-1]++;next.pre="";ok=c>=0&&compare(have,next)<0;break;default:ok=c==0;}
            if(!ok)return false;
        }
        return true;
    }
    /** The name Fabric gives a Minecraft version: 26.4.1-rc-3 is 26.4.1-rc.3 and 26.5-snapshot-2 is 26.5-alpha.2. */
    static String minecraft(String id){return id.replaceFirst("-snapshot-([0-9]+)$","-alpha.$1").replaceFirst("-(rc|pre)-([0-9]+)$","-$1.$2");}
}
