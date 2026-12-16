package org.ps4java.services;

import java.util.*;
import net.fabricmc.loader.api.Version;
import net.fabricmc.loader.api.metadata.version.VersionPredicate;
import net.fabricmc.loader.impl.game.minecraft.McVersionLookup;

/** AliLauncher, created and maintained by AliHashemYT. 2.70, PC only: FabricRange against the packaged Fabric Loader.
 * Arguments: a file with one real range per line. Every range is asked about every version; made-up ones are added. */
public final class RangeOracle {
    public static void main(String[]a)throws Exception{
        Set<String>ranges=new LinkedHashSet<>(java.nio.file.Files.readAllLines(java.nio.file.Path.of(a[0]))),versions=new LinkedHashSet<>();
        String[]ids={"1.13.2","1.14","1.14.4","1.15.2","1.16.2","1.16.5","1.17","1.17.1","1.18","1.18.1","1.18.2","1.19","1.19.2","1.19.3","1.19.4","1.20","1.20.2","1.20.3","1.20.4","26.3","26.4","26.4.1","26.4.1-rc-3","26.4-pre-2","26.4-snapshot-10","26.5-snapshot-1","26.5","26.5-rc-1","26.10.2"};
        for(String id:ids){String mine=FabricRange.minecraft(id);String real=McVersionLookup.normalizeVersion(id,McVersionLookup.getRelease(id));if(!mine.equals(real))throw new AssertionError(id+" "+mine+" "+real);versions.add(mine);}
        versions.addAll(Arrays.asList("0.5.8+mc1.20.4","mc1.16.5-0.2.0+build.4","0.4.10+build.24","2.1.2+1.20.4-fabric","3.6.6+1.20.4-fabric","0.97.3+1.20.4","17","25","0.20.1","0.14.19","1.0.0-beta.2","1.0.0-beta.11","1.0.0-beta","1","1.0","abc","1.x","+1.0","1..2","1.2-","01.02"));
        Random r=new Random(270);String[]ops={"",">=","<=",">","<","=","~","^"},tails={"","-","-rc.1","-alpha.2","+build.3",".x",".X",".*","-beta","-rc.1+x"};
        for(int n=0;n<30000;n++){StringBuilder s=new StringBuilder();for(int t=0;t<=r.nextInt(3);t++){if(t>0)s.append(" ");s.append(ops[r.nextInt(ops.length)]);int parts=1+r.nextInt(3);for(int i=0;i<parts;i++)s.append(i>0?".":"").append(r.nextInt(4)==0?26:r.nextInt(6));s.append(tails[r.nextInt(tails.length)]);}ranges.add(s.toString());}
        for(int n=0;n<300;n++)versions.add((r.nextInt(3)==0?26:r.nextInt(5))+"."+r.nextInt(5)+(r.nextBoolean()?"."+r.nextInt(4):"")+tails[new int[]{0,0,1,2,3,4,8,9}[r.nextInt(8)]]);
        ranges.addAll(Arrays.asList("*",""," ",">= 1.20","1.20.x",">=1.20 <1.21","x","1.x.x","1.x.2","~1.x","abc",">abc",">=abc","unknown"));
        List<String>v=new ArrayList<>(versions);List<Version>real=new ArrayList<>();for(String s:v){Version x=null;try{x=Version.parse(s);}catch(Exception no){}real.add(x);}
        long asked=0,yes=0,refused=0;
        for(String range:ranges){
            VersionPredicate p=null;try{p=VersionPredicate.parse(range);}catch(Exception no){}
            for(int i=0;i<v.size();i++){if(real.get(i)==null)continue;
                Boolean mine;try{mine=FabricRange.fits(range,v.get(i));}catch(java.io.IOException no){mine=null;}
                asked++;if(p==null){refused++;if(mine!=null&&mine)throw new AssertionError("Fabric refuses the range \""+range+"\", mine accepts "+v.get(i));continue;}
                boolean theirs=p.test(real.get(i));if(theirs)yes++;if(mine==null||mine!=theirs)throw new AssertionError("\""+range+"\" with "+v.get(i)+": Fabric "+theirs+", mine "+mine);}
        }
        System.out.println("RANGE_ORACLE_PASS ranges="+ranges.size()+" versions="+v.size()+" questions="+asked+" yes="+yes+" refused="+refused);
    }
}
