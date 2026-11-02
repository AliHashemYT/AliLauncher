from pathlib import Path
HERE=Path(__file__).parent;SOURCE=HERE.parent/'hotspot-c1-validation-v4'
for name in ['C1Validation.java','session.cpp','status.cpp']:
 target=HERE/name;assert not target.exists();text=(SOURCE/name).read_text(encoding='utf-8')
 if name=='session.cpp':
  start=text.index('          jfieldID a=');end=text.index('\n        }',start)
  text=text[:start]+'''          jfieldID a=nullptr,b=nullptr,c=nullptr,d=nullptr;
          a=env->GetStaticFieldID(klass,"lastElapsedNs","J");if(!a||env->ExceptionCheck())code=8;
          if(!code){b=env->GetStaticFieldID(klass,"lastChecksum","J");if(!b||env->ExceptionCheck())code=8;}
          if(!code){c=env->GetStaticFieldID(klass,"lastChecks","I");if(!c||env->ExceptionCheck())code=8;}
          if(!code){d=env->GetStaticFieldID(klass,"lastNativeStatus","I");if(!d||env->ExceptionCheck())code=8;}
          if(!code){elapsed=env->GetStaticLongField(klass,a);checksum=env->GetStaticLongField(klass,b);checks=env->GetStaticIntField(klass,c);status=env->GetStaticIntField(klass,d);
            if(env->ExceptionCheck()||elapsed<=0||checksum!=-42015391744LL||checks!=144||status!=31)code=9;}
'''+text[end:]
  text=text.replace('  int exception=env->ExceptionCheck()?1:0;','  int exception=env->ExceptionCheck()?1:0;\n  if(exception&&!code)code=6;')
 target.write_text(text,encoding='utf-8',newline='\n')
