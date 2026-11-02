#!/usr/bin/env python3
"""Build a source-only BSD java.base candidate; never import host runtime classes.

The host JDK is build tooling only. The image contains pinned BSD/Unix Java
bytecode and resources, but no PS4 native libraries and is not a usable runtime.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PIN = "4393b4c31a406bdf46aea1c092c1828846a5b962"
SRC = ROOT / ".deps/openjdk17-bsd"
JDK = ROOT / ".deps/jdk-17.0.16+8"
OUT = ROOT / "build/openjdk-runtime-image"
GENERATORS = ["spp", "generatecharacter", "charsetmapping", "cldrconverter",
              "generateemojidata", "generatelsrequivmaps", "intpoly", "compileproperties",
              "generatecurrencydata", "tzdb", "generatecacerts", "makejavasecurity"]
MAKE_GENERATORS = ["Buffer", "VarHandles", "ScopedMemoryAccess", "CharacterData",
                   "CharsetMapping", "CharsetCoder", "Exceptions", "EmojiData"]


def digest(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def item(path):
    p = Path(path)
    return {"path": str(p), "sha256": digest(p), "bytes": p.stat().st_size}


def response(path, args):
    # javac response files support quoted forward-slash paths; no shell involved.
    path.write_text("\n".join('"' + str(a).replace("\\", "/").replace('"', '\\"') + '"'
                              for a in args) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--generate-only", action="store_true")
    ap.add_argument("--output", type=Path, default=OUT,
                    help="Owned build output directory; can use another Windows volume")
    ap.add_argument("--report", type=Path, default=ROOT / "artifacts/openjdk-runtime-image.json",
                    help="Report path; use a separate report while independently reproducing")
    args = ap.parse_args()
    output_root = args.output.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    run = output_root / dt.datetime.now(dt.UTC).strftime("run-%Y%m%dT%H%M%S%fZ")
    run.mkdir()
    gensrc = run / "gensrc/java.base"
    gensrc.mkdir(parents=True)
    report = {"schema": 1, "sourceCommit": PIN, "status": "building",
              "scope": "source-built BSD/unix/share java.base candidate",
              "orbisRuntimeCompatible": False, "javaExecutedOnPs4": False,
              "hostClassesCopied": False, "nativeLibrariesIncluded": False,
              "directory": str(run), "commands": [], "blockers": []}
    report["builder"] = item(Path(__file__))
    build_env = os.environ.copy()
    for key in ("_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "CLASSPATH"):
        build_env.pop(key, None)
    report["javaEnvironmentPolicy"] = "Ambient Java options/classpath removed from child processes"

    def execute(name, command, cwd=ROOT, env=None, accepted=(0,)):
        log = run / (name + ".log")
        with log.open("w", encoding="utf-8") as output:
            result = subprocess.run([str(x) for x in command], cwd=cwd, env=env or build_env,
                                    stdout=output, stderr=subprocess.STDOUT, text=True)
        record = {"name": name, "command": [str(x) for x in command],
                  "exitCode": result.returncode, "log": str(log)}
        report["commands"].append(record)
        print(f"{name}: {result.returncode}", flush=True)
        if result.returncode not in accepted:
            report["blockers"].append({"phase": name, "log": str(log),
                                       "tail": log.read_text(encoding="utf-8")[-6000:]})
            raise RuntimeError(name + " failed")
        return log

    def tool(name, cls, *arguments):
        return execute(name, [JDK / "bin/java.exe", "-Dfile.encoding=UTF-8", "-cp", run / "tools",
                              cls, *arguments])

    def write(relative, text):
        p = gensrc / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        return p

    try:
        git = ["git", "-c", "safe.directory=" + str(SRC), "-C", str(SRC)]
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        if head != PIN:
            raise RuntimeError("Pinned OpenJDK source commit mismatch")
        source_status = subprocess.check_output([*git, "status", "--porcelain",
                                                 "--untracked-files=no"], text=True).strip()
        if source_status:
            raise RuntimeError("Pinned upstream source contains tracked modifications")
        report["hostTools"] = [item(JDK / "bin" / name) for name in ("java.exe", "javac.exe", "jmod.exe", "jlink.exe", "jimage.exe")]
        report["hostToolRelease"] = item(JDK / "release")
        toolsrc = SRC / "make/jdk/src/classes/build/tools"
        tools = sorted(p for folder in GENERATORS for p in (toolsrc / folder).rglob("*.java"))
        tools += [toolsrc / "module/GenModuleLoaderMap.java"]
        # Same package relocation as upstream make/CopyInterimTZDB.gmk. These
        # copies are build tools only and are never runtime image classes.
        tzdb_copies = run / "tool-sources/build/tools/tzdb"
        tzdb_copies.mkdir(parents=True)
        for name in ("ZoneRules.java", "ZoneOffsetTransition.java", "ZoneOffsetTransitionRule.java", "Ser.java"):
            original = SRC / "src/java.base/share/classes/java/time/zone" / name
            generated = tzdb_copies / name
            generated.write_text(original.read_text(encoding="utf-8").replace("package java.time.zone", "package build.tools.tzdb"),
                                 encoding="utf-8", newline="\n")
            tools.append(generated)
        rsp = run / "tools.args"
        response(rsp, ["-encoding", "UTF-8", "-d", run / "tools", *tools])
        execute("compile-generators", [JDK / "bin/javac.exe", "@" + str(rsp)])

        # Execute the pinned upstream generator recipes unchanged. Relative paths
        # avoid GNU make's whitespace ambiguity in this Windows workspace.
        if SRC.drive.lower() == run.drive.lower():
            relsrc = Path(os.path.relpath(SRC, run)).as_posix()
            reljdk = Path(os.path.relpath(JDK, run)).as_posix()
        else:
            # Local junctions let unmodified upstream GNU make recipes use
            # relative whitespace-free paths when output is on another drive.
            for name, target in (("input-source", SRC), ("input-jdk", JDK)):
                alias = run / name
                execute("junction-" + name, ["cmd", "/d", "/c", "mklink", "/J", alias, target])
                if alias.resolve() != target.resolve():
                    raise RuntimeError("Build input junction resolved to unexpected directory")
            relsrc = "input-source"
            reljdk = "input-jdk"
        make = ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin/mingw32-make.exe"
        bash = Path("D:/Git/bin/bash.exe")
        if not bash.is_file():
            raise RuntimeError("Git bash build dependency absent: D:/Git/bin/bash.exe")
        makefile = run / "generators.mk"
        classes = {"TOOL_SPP": "spp.Spp", "TOOL_GENERATECHARACTER": "generatecharacter.GenerateCharacter",
                   "TOOL_CHARSETMAPPING": "charsetmapping.Main", "TOOL_GENERATEEMOJIDATA": "generateemojidata.GenerateEmojiData"}
        wrapper = f"""SHELL := {bash.as_posix()}
.SHELLFLAGS := -c
.DEFAULT_GOAL := all
TOPDIR := {relsrc}
SUPPORT_OUTPUTDIR := .
OPENJDK_TARGET_OS := bsd
DEBUG_LEVEL := release
RM := rm -f
MV := mv
SED := sed
TR := tr
CAT := cat
PRINTF := printf
AWK := awk
SH := sh
TOUCH := touch
empty :=
SPACE := $(empty) $(empty)
define NEWLINE


endef
MakeDir = mkdir -p $1
MakeTargetDir = mkdir -p $(@D)
ExecuteWithLog = $2
LogInfo =
LogSetupMacroEntry =
"""
        for name, cls in classes.items():
            wrapper += f"{name} := {reljdk}/bin/java.exe -Dfile.encoding=UTF-8 -cp tools build.tools.{cls}\n"
        for name in MAKE_GENERATORS:
            wrapper += f"include $(TOPDIR)/make/modules/java.base/gensrc/Gensrc{name}.gmk\n"
        wrapper += "all: $(TARGETS)\n"
        makefile.write_text(wrapper, encoding="utf-8", newline="\n")
        env = build_env.copy()
        env["PATH"] = "D:/Git/usr/bin;D:/Git/bin;" + env["PATH"]
        # Native Java tools consume the Windows-compatible relative arguments.
        env["MSYS2_ARG_CONV_EXCL"] = "*"
        execute("generate-upstream-recipes", [make, "-f", "generators.mk", "-j", str(args.jobs)], cwd=run, env=env)

        def replace_template(relative, output, values):
            template = SRC / relative
            data = template.read_text(encoding="utf-8")
            for key, value in values.items():
                data = data.replace("@@" + key + "@@", str(value))
            unresolved = re.findall(r"@@[^@]+@@", data)
            if unresolved:
                raise RuntimeError("Unresolved template values: " + str(unresolved))
            return write(output, data)

        versions = dict(re.findall(r"^(DEFAULT_[A-Z0-9_]+)=(.*)$",
                                  (SRC / "make/conf/version-numbers.conf").read_text(), re.M))
        update = versions["DEFAULT_VERSION_UPDATE"].split()[0]
        version = "17.0." + update
        replace_template("src/java.base/share/classes/java/lang/VersionProps.java.template", "java/lang/VersionProps.java", {
            "LAUNCHER_NAME": "PS4Java", "RUNTIME_NAME": "OpenJDK PS4 Research Runtime", "VERSION_SHORT": version,
            "VERSION_STRING": version + "+0-ps4-research", "VERSION_NUMBER": version, "VERSION_PRE": "", "VERSION_BUILD": "0",
            "VERSION_OPT": "ps4-research", "VERSION_DATE": versions["DEFAULT_VERSION_DATE"], "VERSION_CLASSFILE_MAJOR": "61",
            "VERSION_CLASSFILE_MINOR": "0", "VERSION_SPECIFICATION": "17", "VENDOR_VERSION_STRING": "PS4 research candidate",
            "VENDOR": "PS4 Java research project", "VENDOR_URL": "https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain",
            "VENDOR_URL_BUG": "", "VENDOR_URL_VM_BUG": ""})
        replace_template("src/java.base/share/classes/javax/crypto/JceSecurity.java.template", "javax/crypto/JceSecurity.java",
                         {"JCE_DEFAULT_POLICY": "unlimited"})
        modulemap = gensrc / "jdk/internal/module/ModuleLoaderMap.java"
        modulemap.parent.mkdir(parents=True, exist_ok=True)
        tool("generate-module-loader-map", "build.tools.module.GenModuleLoaderMap", "-boot", "java.base", "-o", modulemap,
             SRC / "src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java")
        equiv = gensrc / "sun/util/locale/LocaleEquivalentMaps.java"
        equiv.parent.mkdir(parents=True, exist_ok=True)
        tool("generate-language-equivalence", "build.tools.generatelsrequivmaps.EquivMapsGenerator",
             SRC / "make/data/lsrdata/language-subtag-registry.txt", equiv, "2026")
        tool("generate-integer-polynomials", "build.tools.intpoly.FieldGen", toolsrc / "intpoly/header.txt", gensrc)
        tool("generate-cldr-base", "build.tools.cldrconverter.CLDRConverter", "-base", SRC / "make/data/cldr/common",
             "-baselocales", "en-US", "-o", gensrc, "-basemodule", "-year", "2026", "-zntempfile",
             SRC / "src/java.base/share/classes/java/time/format/ZoneName.java.template", "-tzdatadir", SRC / "make/data/tzdata")
        # Locale metadata describes exactly the source resource bundles included.
        locale_template = SRC / "src/java.base/share/classes/sun/util/locale/provider/LocaleDataMetaInfo-XLocales.java.template"
        locale = locale_template.read_text(encoding="utf-8").replace("#warn This file is preprocessed before being compiled", "// Generated from pinned source resources")
        locale = locale.replace("#Lang#", "Base").replace("#Package#", "sun.util.locale.provider")
        base_locales = set()
        for kind in ("FormatData", "CollationData", "BreakIteratorInfo", "BreakIteratorRules", "TimeZoneNames", "LocaleNames", "CurrencyNames", "CalendarData"):
            names = {p.stem.replace(kind + "_", "").replace("_", "-") for p in (SRC / "src/java.base/share/classes/sun").rglob(kind + "_*")
                     if p.suffix in (".java", ".properties")}
            available = sorted(names & {"en", "en-US"})
            base_locales.update(available)
            locale = locale.replace("#" + kind + "_Locales#", (" " + " ".join(available)) if available else "")
        locale = locale.replace("#AvailableLocales_Locales#", " ".join(sorted(base_locales)))
        write("sun/util/locale/provider/BaseLocaleDataMetaInfo.java", locale)
        # Convert the same source resource directories as java.base/Gensrc.gmk.
        for folder, superclass in (("sun/launcher/resources", "ListResourceBundle"), ("sun/util/resources", "sun.util.resources.LocaleNamesBundle")):
            for properties in sorted((SRC / "src/java.base/share/classes" / folder).rglob("*.properties")):
                target = gensrc / properties.relative_to(SRC / "src/java.base/share/classes").with_suffix(".java")
                target.parent.mkdir(parents=True, exist_ok=True)
                tool("properties-" + properties.stem, "build.tools.compileproperties.CompileProperties", properties, target, superclass)

        # Target constants come from the Orbis compiler/sysroot, never host headers.
        sdk = ROOT / ".deps/openorbis-0.5.4"
        clang = ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang.exe"
        report["targetConstantCompiler"] = item(clang)
        report["targetConstantInputs"] = []
        for source, destination in (("src/java.base/unix/classes/sun/nio/fs/UnixConstants.java.template", "sun/nio/fs/UnixConstants.java"),
                                    ("src/java.base/share/classes/sun/nio/ch/SocketOptionRegistry.java.template", "sun/nio/ch/SocketOptionRegistry.java")):
            p = SRC / source
            dependency_file = run / (Path(destination).stem + ".d")
            result = execute("preprocess-" + Path(destination).stem, [clang, "--target=x86_64-pc-freebsd12-elf", "-isysroot", sdk,
                             "-isystem", sdk / "include", "-D__ORBIS__", "-D_ALLBSD_SOURCE", "-D_BSDONLY_SOURCE", "-E", "-P", "-MD",
                             "-MF", dependency_file, "-x", "c", p])
            dependencies = dependency_file.read_text(encoding="utf-8").replace("\\\n", " ").split(": ", 1)[1]
            known = {i["path"] for i in report["targetConstantInputs"]}
            for name in shlex.split(dependencies):
                dependency = Path(name)
                if not dependency.is_absolute():
                    dependency = ROOT / dependency
                if str(dependency) not in known:
                    report["targetConstantInputs"].append(item(dependency))
                    known.add(str(dependency))
            data = result.read_text(encoding="utf-8")
            if "@@START_HERE@@" not in data:
                raise RuntimeError("Target constant preprocessing lost marker")
            copyright_header = p.read_text(encoding="utf-8").split("@@END_COPYRIGHT@@")[0]
            body = data.split("@@START_HERE@@", 1)[1].replace("PREFIX_", "")
            write(destination, copyright_header + "\n// Generated with Orbis target headers\n" + body)

        report["generatedSources"] = [item(p) for p in sorted(gensrc.rglob("*.java"))]
        if args.generate_only:
            report["status"] = "generated"
            return
        selected = {}
        exclusions = {"sun/text/resources/BreakIteratorRules.java", "jdk/internal/module/ModuleLoaderMap.java"}
        # More specific BSD source overrides unix/share sources by package path.
        for folder in ("share", "unix", "bsd"):
            for p in sorted((SRC / "src/java.base" / folder / "classes").rglob("*.java")):
                relative = p.relative_to(SRC / "src/java.base" / folder / "classes").as_posix()
                if relative not in exclusions and "/doc-files/" not in relative:
                    selected[relative] = p
        for p in sorted(gensrc.rglob("*.java")):
            selected[p.relative_to(gensrc).as_posix()] = p
        report["selectedSourceCount"] = len(selected)
        report["javaSources"] = [item(p) for p in selected.values()]
        classes = run / "classes/java.base"
        classes.mkdir(parents=True)
        rsp = run / "java-base.args"
        response(rsp, ["-encoding", "UTF-8", "-source", "17", "-target", "17", "-XDstringConcat=inline",
                       "-Xlint:none", "-Xmaxerrs", "1000", "--system", "none", "--patch-module", "java.base=" + os.pathsep.join(str(p) for p in [
                       SRC / "src/java.base/share/classes", SRC / "src/java.base/unix/classes", SRC / "src/java.base/bsd/classes", gensrc]),
                       "-d", classes, *selected.values()])
        execute("compile-java-base", [JDK / "bin/javac.exe", "-J-Xmx1500m", "@" + str(rsp)])
        report["classCount"] = len(list(classes.rglob("*.class")))
        # Retain upstream data resources; no native binary or host class is copied.
        suffixes = {".icu", ".dat", ".spp", ".nrm", ".properties"}
        for folder in ("share", "unix", "bsd"):
            base = SRC / "src/java.base" / folder / "classes"
            for p in sorted(base.rglob("*")):
                if p.is_file() and p.suffix in suffixes:
                    target = classes / p.relative_to(base)
                    if (gensrc / p.relative_to(base).with_suffix(".java")).is_file():
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(p, target)
        lib = run / "lib"
        conf = run / "conf"
        (lib / "security").mkdir(parents=True)
        (conf / "security").mkdir(parents=True)
        tool("generate-unicode-names", "build.tools.generatecharacter.CharacterName", SRC / "make/data/unicodedata/UnicodeData.txt",
             classes / "java/lang/uniName.dat")
        tool("generate-currency", "build.tools.generatecurrencydata.GenerateCurrencyData", "-o", classes / "java/util/currency.data",
             "-i", SRC / "make/data/currency/CurrencyData.properties")
        tool("generate-tzdb", "build.tools.tzdb.TzdbZoneRulesCompiler", "-srcdir", SRC / "make/data/tzdata", "-dstfile", lib / "tzdb.dat",
             "africa", "antarctica", "asia", "australasia", "europe", "northamerica", "southamerica", "backward", "etcetera", "gmt", "jdk11_backward")
        tool("generate-cacerts", "build.tools.generatecacerts.GenerateCacerts", SRC / "make/data/cacerts", lib / "security/cacerts")
        tool("generate-java-security", "build.tools.makejavasecurity.MakeJavaSecurity", SRC / "src/java.base/share/conf/security/java.security",
             conf / "security/java.security", "bsd", "amd64", "unlimited")
        shutil.copyfile(SRC / "src/java.base/share/conf/security/java.policy", conf / "security/java.policy")
        shutil.copyfile(SRC / "src/java.base/share/lib/security/default.policy", lib / "security/default.policy")
        report["generatedData"] = [item(p) for base in (lib, conf) for p in sorted(base.rglob("*")) if p.is_file()]
        jmods = run / "jmods"
        jmods.mkdir()
        legal = run / "legal"
        legal.mkdir()
        for name in ("LICENSE", "ASSEMBLY_EXCEPTION", "ADDITIONAL_LICENSE_INFO"):
            shutil.copyfile(SRC / name, legal / (name + ".txt"))
        report["licenseInputs"] = [item(SRC / name) for name in ("LICENSE", "ASSEMBLY_EXCEPTION", "ADDITIONAL_LICENSE_INFO")]
        execute("create-java-base-jmod", [JDK / "bin/jmod.exe", "create", "--class-path", classes, "--target-platform", "freebsd-amd64",
                                         "--module-version", version, "--libs", lib, "--config", conf, "--legal-notices", legal,
                                         "--date", "2026-07-21T00:00:00Z", jmods / "java.base.jmod"])
        image = run / "image"
        execute("link-bytecode-image", [JDK / "bin/jlink.exe", "--module-path", jmods, "--add-modules", "java.base", "--output", image,
                                       "--endian", "little", "--disable-plugin", "system-modules", "--disable-plugin", "generate-jli-classes",
                                       "--no-man-pages", "--no-header-files"])
        execute("verify-jimage", [JDK / "bin/jimage.exe", "verify", image / "lib/modules"])
        execute("list-jimage", [JDK / "bin/jimage.exe", "list", image / "lib/modules"])
        verification_source = ROOT / "native/openjdk/image-verify.java"
        execute("compile-image-verifier", [JDK / "bin/javac.exe", "--add-exports", "java.base/jdk.internal.jimage=ALL-UNNAMED",
                                           "-d", run / "tools", verification_source])
        verification_log = execute("verify-source-class-bytes", [JDK / "bin/java.exe", "--add-exports", "java.base/jdk.internal.jimage=ALL-UNNAMED",
                                     "-cp", run / "tools", "ImageVerifier", image / "lib/modules", classes, jmods / "java.base.jmod"])
        report["imageClassVerification"] = json.loads(verification_log.read_text(encoding="utf-8"))
        report["imageVerifier"] = item(verification_source)
        report["runtimeImage"] = item(image / "lib/modules")
        report["javaBaseJmod"] = item(jmods / "java.base.jmod")
        report["classFiles"] = [item(p) for p in sorted(classes.rglob("*.class"))]
        report["status"] = "built_candidate"
        report["blockers"] += [{"phase": "native_runtime", "reason": "No native libjava/libnio/libnet/jvm binaries in this source-bytecode image; BSD native services, JVM creation and Java execution remain unverified."},
                                {"phase": "resource_data", "reason": "Generated break iterator data, blocked certificate list, public suffix list and crypto policy jars are not yet assembled."}]
    except Exception as exc:
        report["status"] = "blocked"
        report["error"] = str(exc)
        print(str(exc), file=sys.stderr)
    finally:
        report["sourceGenerationInputs"] = [item(p) for base in (SRC / "make/modules/java.base", SRC / "make/data", SRC / "make/jdk/src/classes/build/tools")
                                             for p in sorted(base.rglob("*")) if p.is_file()]
        report["generatedSources"] = [item(p) for p in sorted(gensrc.rglob("*.java"))]
        target = args.report.resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(report, indent=2) + "\n"
        target.write_text(text, encoding="utf-8")
        (run / "build-report.json").write_text(text, encoding="utf-8")
        print(json.dumps({"status": report["status"], "report": str(target), "directory": str(run),
                          "sources": report.get("selectedSourceCount"), "classes": report.get("classCount"),
                          "image": report.get("runtimeImage")}), flush=True)
    if report["status"] == "blocked":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
