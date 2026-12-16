package org.ps4java.services;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: reads the names inside a Java class file without loading it: classes, members it uses, members it has. */
final class ClassFacts {
    private final byte[]b;private final int[]at;private final int end;
    ClassFacts(byte[]data)throws IOException{
        b=data;if(b.length<24||u2(0)!=0xcafe||u2(2)!=0xbabe)throw new IOException("Not a class file");
        int count=u2(8),p=10;at=new int[count];
        for(int i=1;i<count;i++){at[i]=p;int tag=u1(p);
            switch(tag){case 1:p+=3+u2(p+1);break;case 3:case 4:case 9:case 10:case 11:case 12:case 17:case 18:p+=5;break;
                case 5:case 6:p+=9;i++;break;case 7:case 8:case 16:case 19:case 20:p+=3;break;case 15:p+=4;break;default:throw new IOException("Unknown class file entry");}}
        end=p;u2(p+6);
    }
    private int u1(int p)throws IOException{if(p<0||p>=b.length)throw new IOException("Class file ends early");return b[p]&255;}
    private int u2(int p)throws IOException{return u1(p)<<8|u1(p+1);}
    private long u4(int p)throws IOException{return (long)u2(p)<<16|u2(p+2);}
    private int slot(int i,int tag)throws IOException{if(i<1||i>=at.length||at[i]==0||u1(at[i])!=tag)throw new IOException("Broken class file");return at[i];}
    private String text(int i)throws IOException{int p=slot(i,1),n=u2(p+1);if(p+3+n>b.length)throw new IOException("Class file ends early");return new String(b,p+3,n,StandardCharsets.UTF_8);}
    /** Every class this one names; array marks are taken off and arrays of numbers are left out. */
    void classes(Collection<String>out)throws IOException{
        for(int i=1;i<at.length;i++)if(at[i]!=0&&b[at[i]]==7){String n=text(u2(at[i]+1));
            if(n.startsWith("[")){int d=0;while(d<n.length()&&n.charAt(d)=='[')d++;n=n.substring(d);if(!n.startsWith("L")||!n.endsWith(";"))continue;n=n.substring(1,n.length()-1);}
            out.add(n);}
    }
    /** "owner name descriptor" of every method this class calls. */
    Set<String>calls()throws IOException{
        Set<String>all=new HashSet<>();for(int i=1;i<at.length;i++)if(at[i]!=0&&(b[at[i]]==10||b[at[i]]==11)){int n=slot(u2(at[i]+3),12);all.add(text(u2(slot(u2(at[i]+1),7)+1))+" "+text(u2(n+1))+" "+text(u2(n+3)));}return all;
    }
    /** "name descriptor" of the fields (first list) and methods (second list) the class declares. */
    List<List<String>>members()throws IOException{
        int p=end+6;p+=2+2*u2(p);List<List<String>>all=new ArrayList<>();
        for(int kind=0;kind<2;kind++){List<String>names=new ArrayList<>();int n=u2(p);p+=2;
            for(int i=0;i<n;i++){names.add(text(u2(p+2))+" "+text(u2(p+4)));int attributes=u2(p+6);p+=8;for(int a=0;a<attributes;a++){long size=u4(p+2);if(size>b.length)throw new IOException("Class file ends early");p+=6+(int)size;}}
            all.add(names);}
        return all;
    }
}
