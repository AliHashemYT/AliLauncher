"""Validate package-bound UI, USB directory paging and services with host fixtures."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, JDK, bind, output, report, run
from c2_embed import once


def main():
    out=output('alilauncher-native253-tests')
    front=json.loads((ROOT/'artifacts/frontend253.json').read_text())
    tree=Path(front['outputDirectory'])/'frontend-source'
    baseline=HERE.parent/'launcher-v251'
    test=(baseline/'native/reference_usb.cpp').read_text()
    test=once(test,'if(mode==0)return 0;', '''if(mode==0)return 0;
 if(mode>=8 && (reads==1 || mode==11)){
   unsigned char dot[12]={1,0,0,0,12,0,4,1,'.',0,0,0};memcpy(buffer,dot,12);return 12;
 }
 if(mode==9)return 0;
 if(mode==10)return (int)0x80020005u;''')
    test=once(test,' check(ali_usb251_error(-38', ''' reset();mode=8;r=ali_usb251_probe("/usb0",api);check(r.accessible&&r.entries==2&&r.childEntries==1&&reads==2&&closes==1);
 reset();mode=9;r=ali_usb251_probe("/usb0",api);check(r.accessible&&r.entries==1&&!r.childEntries&&reads==2&&closes==1);
 reset();mode=10;r=ali_usb251_probe("/usb0",api);check(!r.accessible&&r.readCode==EIO&&closes==1);
 reset();mode=11;r=ali_usb251_probe("/usb0",api);check(!r.accessible&&r.readCode==EOVERFLOW&&reads==128&&closes==1);
 check(ali_usb251_error(-38''')
    src=out/'test-usb.cpp';src.write_text(test)
    commands=[]
    def step(cmd,label):commands.append(run(cmd,out,label))
    step([LLVM/'clang++.exe','-std=c++17','-static','-I',HERE/'usb',src,'-o',out/'usb.exe'],'compile-usb')
    step([out/'usb.exe'],'test-usb')
    step([LLVM/'clang++.exe','-std=c++17','-O2','-static','-ffunction-sections','-Wl,--gc-sections',
          '-I',tree/'core',tree/'core/store.cpp',HERE/'test_profiles.cpp','-o',out/'store.exe'],'compile-profile-store')
    step([out/'store.exe',(out/'new-store').as_posix()],'persist-and-reopen-isolated-profiles')
    ui=json.loads((ROOT/'artifacts/alilauncher-ui251-reference-v1.json').read_text())
    cmd=[t.replace(str(baseline/'core'),str(tree/'core')) for t in ui['command']]
    ui_test=out/'reference_usb_ui.cpp'
    ui_test.write_text(once((baseline/ui_test.name).read_text(),'CHECK(presets==2);lc_input(u,s,LC_CIRCLE,&out);',
        'CHECK(presets==2);lc_input(u,s,LC_RIGHT,&out);CHECK(u.key==2);lc_input(u,s,LC_CROSS,&out);'))
    cmd[cmd.index(str(baseline/ui_test.name))]=str(ui_test)
    cmd[-1]=str(out/'ui.exe')
    step(cmd,'compile-ui')
    step([out/'ui.exe',HERE.parent/'launcher-v231/assets/font.bin'],'test-ui')
    jar=front['jar']
    assert bind(jar['path'])==jar
    classes=out/'classes'
    files=['FileManagerReference','UsbReference','NativeUsbReference']
    step([JDK/'javac.exe','-cp',jar['path'],'-d',classes,*[baseline/'services'/(n+'.java') for n in files]],'compile-services-fixtures')
    for n in files:
        step([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',str(classes)+';'+jar['path'],'org.ps4java.services.'+n,out/('fixture-'+n)],n)
    report('mega253-regression.json',dict(front=bind(ROOT/'artifacts/frontend253.json'),commands=commands,
        sources=[bind(__file__),bind(HERE/'usb/usb_probe.h')],physicalTested=False))


if __name__=='__main__':
    main()
