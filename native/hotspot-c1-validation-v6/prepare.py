from pathlib import Path
HERE=Path(__file__).parent;SOURCE=HERE.parent/'hotspot-c1-validation-v5'
for name in ['C1Validation.java','session.cpp','status.cpp']:
 target=HERE/name;assert not target.exists();text=(SOURCE/name).read_text(encoding='utf-8')
 if name=='session.cpp':
  old='          if(!code){elapsed=env->GetStaticLongField(klass,a);checksum=env->GetStaticLongField(klass,b);checks=env->GetStaticIntField(klass,c);status=env->GetStaticIntField(klass,d);\n            if(env->ExceptionCheck()||elapsed<=0||checksum!=-42015391744LL||checks!=144||status!=31)code=9;}'
  new='''          if(!code){elapsed=env->GetStaticLongField(klass,a);if(env->ExceptionCheck())code=9;}
          if(!code){checksum=env->GetStaticLongField(klass,b);if(env->ExceptionCheck())code=9;}
          if(!code){checks=env->GetStaticIntField(klass,c);if(env->ExceptionCheck())code=9;}
          if(!code){status=env->GetStaticIntField(klass,d);if(env->ExceptionCheck())code=9;}
          if(!code&&(elapsed<=0||checksum!=-42015391744LL||checks!=144||status!=31))code=9;'''
  assert text.count(old)==1;text=text.replace(old,new)
 target.write_text(text,encoding='utf-8',newline='\n')
