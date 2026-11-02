from pathlib import Path
HERE=Path(__file__).parent;SOURCE=HERE.parent/'hotspot-c1-validation-v2'
for name in ['C1Validation.java','session.cpp','status.cpp']:
 target=HERE/name;assert not target.exists();text=(SOURCE/name).read_text(encoding='utf-8')
 if name=='C1Validation.java':
  text=text.replace('    private static volatile int sink;','    private static volatile int sink;\n    public static long lastElapsedNs,lastChecksum;\n    public static int lastChecks,lastNativeStatus;')
  text=text.replace('        int result=3+(status==31?4:0);','        lastElapsedNs=elapsed;lastChecksum=checksum;lastChecks=checks;lastNativeStatus=status;\n        int result=3+(status==31?4:0);')
 if name=='session.cpp':
  text=text.replace('  int code=3,result=-1,registered=0;','  int code=3,result=-1,registered=0,status=-1,checks=-1;\n  jlong elapsed=0,checksum=0;')
  old='        code=!env->ExceptionCheck()&&result==7?0:5;'
  new=old+'''
        if(!code){
          jfieldID a=env->GetStaticFieldID(klass,"lastElapsedNs","J");
          jfieldID b=env->GetStaticFieldID(klass,"lastChecksum","J");
          jfieldID c=env->GetStaticFieldID(klass,"lastChecks","I");
          jfieldID d=env->GetStaticFieldID(klass,"lastNativeStatus","I");
          if(!a||!b||!c||!d||env->ExceptionCheck())code=8;
          else {elapsed=env->GetStaticLongField(klass,a);checksum=env->GetStaticLongField(klass,b);checks=env->GetStaticIntField(klass,c);status=env->GetStaticIntField(klass,d);
            if(env->ExceptionCheck()||elapsed<=0||checksum!=-42015391744LL||checks!=144||status!=31)code=9;}
        }'''
  assert text.count(old)==1;text=text.replace(old,new)
  old='  if(fflush(output)&&!code)code=7;'
  text=text.replace(old,'''  fprintf(output,"{\\"probe\\":\\"C1_integer_timing\\",\\"nativeMethodStatus\\":%d,\\"checks\\":%d,\\"iterations\\":131072,\\"repetitions\\":2,\\"elapsedNs\\":%lld,\\"checksum\\":%lld,\\"gameplayImprovementClaimed\\":false}\\n",status,checks,(long long)elapsed,(long long)checksum);
'''+old)
 target.write_text(text,encoding='utf-8',newline='\n')
