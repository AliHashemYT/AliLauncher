"""Adapt the source-built BSD class-library recipe to pinned OpenJDK25.

The host JDK is tooling only. No desktop VM binaries/classes are imported.
Generation failures are retained; success still does not establish PS4 boot.
"""
from common import *
verify_sources()
source=ROOT/'native/openjdk/build-runtime-image.py'
text=source.read_text(encoding='utf8')
text=text.replace('4393b4c31a406bdf46aea1c092c1828846a5b962','2ec605459248a1a1414271800a5af2431cd2dabe')
text=text.replace('.deps/openjdk17-bsd','.deps/openjdk25-freebsd').replace('.deps/jdk-17.0.16+8','.deps/jdk25-host/jdk-25.0.1+8')
text=text.replace('ROOT / "build/openjdk-runtime-image"','Path("G:/OrbisCraft-Builds/java25-source-image")')
text=text.replace('ROOT / "artifacts/openjdk-runtime-image.json"','ROOT / "artifacts/java25-source-image-v12.json"')
text=text.replace('ROOT / "native/openjdk/image-verify.java"','ROOT / "native/minecraft-263/Image25Verifier.java"')
text=text.replace('make/data/','src/java.base/share/data/')
text=text.replace('src/java.base/share/data/cldr/common','make/data/cldr/common')
start=text.index('        git = ["git",');end=text.index('        report["hostTools"]',start)
text=text[:start]+'        from common import verify_sources\n        verify_sources()\n'+text[end:]
text=text.replace('"CharsetMapping", "CharsetCoder", "Exceptions", "EmojiData"','"CharsetMapping", "CharsetCoder", "Exceptions", "Regex"')
text=text.replace('GENERATORS = ["spp",','GENERATORS = ["generateextraproperties", "spp",')
text=text.replace('classes = {"TOOL_SPP": "spp.Spp",','classes = {"TOOL_GENERATEEXTRAPROPERTIES": "generateextraproperties.GenerateExtraProperties", "TOOL_SPP": "spp.Spp",')
text=text.replace('version = "17.0." + update','version = "25.0." + update')
text=text.replace('"VERSION_CLASSFILE_MAJOR": "61"','"VERSION_CLASSFILE_MAJOR": "69"').replace('"VERSION_SPECIFICATION": "17"','"VERSION_SPECIFICATION": "25"')
text=text.replace('"-source", "17", "-target", "17"','"-source", "25", "-target", "25"')
text=text.replace('"VENDOR": "PS4 Java research project"','"VENDOR": "AliLauncher by AliHashemYT"')
text=text.replace('"-d", classes, *selected.values()', '"-h", run / "native-headers", "-d", classes, *selected.values()')
text=text.replace('        execute("compile-java-base",','        (run / "native-headers").mkdir()\n        execute("compile-java-base",')
start=text.index('        # Locale metadata describes exactly')
end=text.index('        # Convert the same source resource directories',start)
text=text[:start]+'        # Java25 supplies genuine BaseLocaleDataMetaInfo.java directly.\n'+text[end:]
text=text.replace('        modulemap = gensrc / "jdk/internal/module/ModuleLoaderMap.java"','''        replace_template("src/java.base/share/classes/jdk/internal/util/PlatformProps.java.template", "jdk/internal/util/PlatformProps.java", {
            "OPENJDK_TARGET_OS": "bsd", "OPENJDK_TARGET_CPU": "x64", "OPENJDK_TARGET_CPU_BITS": "64", "OPENJDK_TARGET_CPU_ENDIAN": "little"})
        modulemap = gensrc / "jdk/internal/module/ModuleLoaderMap.java"''')
text=text.replace('for folder, superclass in (("sun/launcher/resources", "ListResourceBundle"),','for folder, superclass in (("sun/security/util/resources", "ListResourceBundle"), ("sun/launcher/resources", "ListResourceBundle"),')
text=text.replace('        shutil.copyfile(SRC / "src/java.base/share/conf/security/java.policy", conf / "security/java.policy")','        # Java25 removed the deprecated SecurityManager policy file.')
text=text.replace('        shutil.copyfile(SRC / "src/java.base/share/lib/security/default.policy", lib / "security/default.policy")','        # No fabricated legacy policy file is introduced.')
text=text.replace('"--target-platform", "freebsd-amd64"','"--target-platform", "bsd-amd64"')
text=text.replace('        image = run / "image"','        from prepare_jlink_host import prepare\n        host_enum_patch = prepare(run, execute)\n        image = run / "image"')
text=text.replace('[JDK / "bin/jlink.exe", "--module-path"','[JDK / "bin/jlink.exe", "-J--patch-module=java.base=" + str(host_enum_patch), "--module-path"')
anchor='        execute("compile-generators", [JDK / "bin/javac.exe", "@" + str(rsp)])'
assert text.count(anchor)==1
text=text.replace(anchor,anchor+'''
        for resource in toolsrc.rglob("*.properties"):
            target = run / "tools/build/tools" / resource.relative_to(toolsrc)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(resource, target)
''')
text=text.replace('OPENJDK_TARGET_OS := bsd','''OPENJDK_TARGET_OS := bsd
MODULE_SRC := $(TOPDIR)/src/java.base
TOPDIR_ALT := $(TOPDIR)
OPENJDK_TARGET_CPU := x86_64
OPENJDK_TARGET_CPU_BITS := 64
OPENJDK_TARGET_CPU_ENDIAN := little
IS_PREINIT_ENV := true
NO_CUSTOM_EXTENSIONS := true''')
text=text.replace('RM := rm -f','ECHO := echo\nRM := rm -f')
text=text.replace('[make, "-f", "generators.mk", "-j", str(args.jobs)]','[make, "-I", "input-source/make/common", "-f", "generators.mk", "-j", str(args.jobs)]')
# Verify the new Java25 generator layout before executing the derived recipe.
assert 'openjdk17-bsd' not in text and '"-target", "17"' not in text
exec(compile(text,str(__file__),'exec'))
