"""Build OpenJDK tzdb.dat from pinned sources without copying a host database."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess

PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
TZFILES = 'africa antarctica asia australasia europe northamerica southamerica backward etcetera gmt jdk11_backward'.split()
INTERIM = ['ZoneRules.java', 'ZoneOffsetTransition.java', 'ZoneOffsetTransitionRule.java', 'Ser.java']
EXPORTS = ['--add-exports', 'java.base/sun.util.calendar=ALL-UNNAMED',
           '--add-exports', 'java.base/jdk.internal.util=ALL-UNNAMED']

REFERENCE = r'''import java.nio.file.*;
import java.time.*;
import java.time.zone.*;
import java.util.*;
import sun.util.calendar.ZoneInfo;
import sun.util.calendar.ZoneInfoFile;
import jdk.internal.util.StaticProperty;

public class TzdbReference {
    static int checks;
    static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }
    static void offsets(String id, String stamp, int expected) {
        Instant instant = Instant.parse(stamp);
        check(ZoneRulesProvider.getRules(id, false).getOffset(instant).getTotalSeconds() == expected,
              "modern offset " + id + " " + stamp);
        ZoneInfo legacy = ZoneInfoFile.getZoneInfo(id);
        check(legacy != null, "legacy region " + id);
        check(legacy.getOffset(instant.toEpochMilli()) == expected * 1000,
              "legacy offset " + id + " " + stamp);
        TimeZone publicLegacy = TimeZone.getTimeZone(id);
        check(publicLegacy.getID().equals(id) && publicLegacy.getOffset(instant.toEpochMilli()) == expected * 1000,
              "public legacy offset " + id + " " + stamp);
    }
    static void transition(String id, String stamp, int before, int after) {
        Instant instant = Instant.parse(stamp);
        ZoneOffsetTransition transition = ZoneRulesProvider.getRules(id, false).nextTransition(instant.minusSeconds(1));
        check(transition != null && transition.getInstant().equals(instant), "transition instant " + id + " " + stamp);
        check(transition.getOffsetBefore().getTotalSeconds() == before &&
              transition.getOffsetAfter().getTotalSeconds() == after, "transition offsets " + id + " " + stamp);
        offsets(id, instant.minusSeconds(1).toString(), before);
        offsets(id, stamp, after);
    }
    static boolean causedByMissingFile(Throwable failure) {
        for (Throwable item = failure; item != null; item = item.getCause())
            if (item instanceof java.io.FileNotFoundException && item.getMessage().contains("tzdb.dat")) return true;
        return false;
    }
    public static void main(String[] args) throws Exception {
        Path expectedHome = Path.of(args[1]).toAbsolutePath().normalize();
        check(Path.of(StaticProperty.javaHome()).toAbsolutePath().normalize().equals(expectedHome), "fixture java.home");
        if (args[0].equals("missing-legacy") || args[0].equals("missing-modern")) {
            check(!Files.exists(expectedHome.resolve("lib/tzdb.dat")), "absent fixture");
            Throwable failure = null;
            try {
                if (args[0].equals("missing-legacy")) ZoneInfoFile.getVersion();
                else ZoneRulesProvider.getRules("Europe/Rome", false);
            } catch (Throwable caught) { failure = caught; }
            check(failure != null && causedByMissingFile(failure), "missing data rejected by actual consumer");
            System.out.println("{\"status\":\"passed\",\"mode\":\"" + args[0] + "\",\"checks\":" + checks + "}");
            return;
        }
        String version = args[2];
        check(ZoneInfoFile.getVersion().equals(version), "legacy TZDB version");
        check(ZoneRulesProvider.getVersions("Europe/Rome").lastKey().equals(version), "modern TZDB version");
        Set<String> modernIds = ZoneRulesProvider.getAvailableZoneIds();
        String[] legacyIds = ZoneInfoFile.getZoneIds();
        Instant winter = Instant.parse("2026-01-15T12:00:00Z");
        Instant summer = Instant.parse("2026-07-15T12:00:00Z");
        for (String id : modernIds) {
            ZoneRules rules = ZoneRulesProvider.getRules(id, false);
            check(rules != null && ZoneRulesProvider.getVersions(id).lastKey().equals(version), "modern decode " + id);
            ZoneInfo old = ZoneInfoFile.getZoneInfo(id);
            check(old != null, "legacy counterpart " + id);
            check(old.getOffset(winter.toEpochMilli()) == rules.getOffset(winter).getTotalSeconds() * 1000,
                  "winter counterpart " + id);
            check(old.getOffset(summer.toEpochMilli()) == rules.getOffset(summer).getTotalSeconds() * 1000,
                  "summer counterpart " + id);
        }
        for (String id : legacyIds) check(ZoneInfoFile.getZoneInfo(id) != null, "legacy decode " + id);
        check(ZoneRulesProvider.getRules("UTC", false).isFixedOffset(), "UTC fixed");
        offsets("UTC", "2026-01-15T12:00:00Z", 0);
        offsets("UTC", "2026-07-15T12:00:00Z", 0);
        transition("Europe/Rome", "2026-03-29T01:00:00Z", 3600, 7200);
        transition("Europe/Rome", "2026-10-25T01:00:00Z", 7200, 3600);
        transition("America/New_York", "2026-03-08T07:00:00Z", -18000, -14400);
        transition("America/New_York", "2026-11-01T06:00:00Z", -14400, -18000);
        check(ZoneRulesProvider.getRules("US/Eastern", false).equals(ZoneRulesProvider.getRules("America/New_York", false)), "modern alias");
        check(ZoneInfoFile.getZoneInfo("US/Eastern").getOffset(summer.toEpochMilli()) == -14400000, "legacy alias");
        System.out.println("{\"status\":\"passed\",\"mode\":\"present\",\"checks\":" + checks +
                           ",\"tzdataVersion\":\"" + version + "\",\"modernZoneIds\":" + modernIds.size() +
                           ",\"legacyZoneIds\":" + legacyIds.length + "}");
    }
}
'''


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def binary_summary(path):
    raw = Path(path).read_bytes()
    pos = 0
    def byte():
        nonlocal pos
        value = raw[pos]; pos += 1
        return value
    def short():
        nonlocal pos
        value = struct.unpack_from('>H', raw, pos)[0]; pos += 2
        return value
    def utf():
        nonlocal pos
        length = short(); value = raw[pos:pos + length].decode('utf-8'); pos += length
        return value
    assert byte() == 1 and utf() == 'TZDB'
    versions = [utf() for _ in range(short())]
    regions = [utf() for _ in range(short())]
    rule_count = short()
    for _ in range(rule_count):
        length = short(); pos += length
    mappings = []
    for _ in versions:
        count = short(); mappings.append(count)
        for _ in range(count):
            assert short() < len(regions) and short() < rule_count
    aliases = []
    for _ in versions:
        count = short(); aliases.append(count)
        for _ in range(count):
            assert short() < len(regions) and short() < len(regions)
    assert pos == len(raw)
    assert regions == sorted(set(regions))
    return dict(formatVersion=1, group='TZDB', versions=versions, regionCount=len(regions),
                uniqueRuleCount=rule_count, regionRuleMappings=mappings, aliasCounts=aliases,
                allBytesConsumed=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--output-base', type=Path, default=Path('D:/PS4-Java-Builds/java-tzdb-build-v1'))
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    root = args.workspace.resolve()
    source = root / '.deps/openjdk17-bsd'
    jdk = root / '.deps/jdk-17.0.16+8'
    report_path = (args.report or root / 'artifacts/java-tzdb-build-v1.json').resolve()
    assert not report_path.exists(), 'Refusing to replace report: ' + str(report_path)
    out = args.output_base.resolve() / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    inputs = {}
    commands = []
    def bind(path):
        result = binding(path)
        old = inputs.setdefault(result['path'], result)
        assert result == old, 'Input changed: ' + result['path']
        return result
    bind(__file__)
    git = ['git', '-c', 'safe.directory=' + str(source), '-C', str(source)]
    assert subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True).strip() == PIN
    tree = subprocess.check_output([*git, 'ls-tree', '-r', PIN], text=True)
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}
    def pinned(path):
        path = Path(path).resolve()
        canonical = path.read_bytes().replace(b'\r\n', b'\n')
        digest = hashlib.sha1(b'blob ' + str(len(canonical)).encode() + b'\0' + canonical).hexdigest()
        assert blobs[path.relative_to(source).as_posix()] == digest, 'Source differs from pin: ' + str(path)
        return bind(path)
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)
    def run(command, name):
        command = list(map(str, command))
        bind(command[0])
        result = subprocess.run(command, env=env, capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=180)
        log = out / (name + '.log')
        with log.open('x', encoding='utf-8') as stream:
            stream.write(result.stdout + result.stderr)
        commands.append(dict(name=name, command=command, exitCode=result.returncode, log=binding(log)))
        assert result.returncode == 0, 'Command failed: ' + str(log)
        return result.stdout

    recipe = source / 'make/modules/java.base/gendata/GendataTZDB.gmk'
    interim_recipe = source / 'make/CopyInterimTZDB.gmk'
    pinned(recipe); pinned(interim_recipe)
    assert re.search(r'TZDATA_TZFILE := ([^\r\n]+)', recipe.read_text()).group(1).split() == TZFILES
    assert all(name in interim_recipe.read_text() for name in INTERIM)
    tzdata = source / 'make/data/tzdata'
    version = re.search(r'tzdata([0-9]{4}[A-z])', (tzdata / 'VERSION').read_text()).group(1)
    original_tools = [source / 'make/jdk/src/classes/build/tools/tzdb' / name
                      for name in ('TzdbZoneRulesCompiler.java', 'TzdbZoneRulesProvider.java')]
    interim_sources = [source / 'src/java.base/share/classes/java/time/zone' / name for name in INTERIM]
    original_files = [tzdata / 'VERSION', *[tzdata / name for name in TZFILES],
                      *original_tools, *interim_sources, recipe, interim_recipe]
    snapshots = []
    for original in original_files:
        pinned(original)
        snapshot = out / 'source-snapshot' / original.relative_to(source)
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, snapshot)
        assert binding(snapshot)['sha256'] == bind(original)['sha256']
        snapshots.append(binding(snapshot))
    legal = out / 'legal'
    legal.mkdir()
    for name in ('LICENSE', 'ASSEMBLY_EXCEPTION', 'ADDITIONAL_LICENSE_INFO'):
        pinned(source / name)
        shutil.copyfile(source / name, legal / name)
    notices = ['OpenJDK tzdb component built from pinned source ' + PIN + '.',
               'Original source preambles below are preserved verbatim; complete input files are retained in source-snapshot.',
               'The IANA files contain public-domain notices and OpenJDK headers. gmt/jdk11_backward and build tools retain GPLv2 + Classpath Exception notices.', '']
    for original in [*[tzdata / name for name in TZFILES], *original_tools, *interim_sources]:
        text = original.read_text(encoding='utf-8')
        if original.suffix == '.java':
            preamble = text.split('package ', 1)[0]
        else:
            lines = text.splitlines(keepends=True)
            end = next((index for index, line in enumerate(lines) if line.strip() and not line.startswith('#')), len(lines))
            preamble = ''.join(lines[:end])
        notices += ['===== ' + original.relative_to(source).as_posix() + ' =====', preamble, '']
    with (legal / 'tzdb-source-notices.txt').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(notices))
    run([jdk / 'bin/java.exe', '-version'], 'host-java-version')

    # ServiceLoader opens java.home/lib/modules while initializing ZoneRulesProvider.
    # Keep this fixture module image source-built; the executing VM/consumer classes
    # remain the host Java17 classes and no host tzdb.dat is used.
    image_report_path = root / 'artifacts/java-logging-image-v1.json'
    bind(image_report_path)
    image_report = json.loads(image_report_path.read_text(encoding='utf-8'))
    assert image_report['sourceCommit'] == PIN and not image_report['hostClassesCopied']
    fixture_image = image_report['runtimeImage']
    assert bind(fixture_image['path']) == fixture_image

    builds = []
    for suffix in ('a', 'b'):
        build = out / ('build-' + suffix)
        generated = build / 'interim-src/build/tools/tzdb'
        generated.mkdir(parents=True)
        generated_sources = []
        for original in interim_sources:
            text = original.read_text(encoding='utf-8')
            assert text.count('package java.time.zone;') == 1
            transformed = text.replace('package java.time.zone;', 'package build.tools.tzdb;')
            target = generated / original.name
            with target.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(transformed)
            generated_sources.append(target)
        classes = build / 'compiler-classes'
        run([jdk / 'bin/javac.exe', '--release', '17', '-encoding', 'UTF-8', '-d', classes,
             *original_tools, *generated_sources], 'compile-compiler-' + suffix)
        runtime_home = build / 'runtime-home'
        (runtime_home / 'lib').mkdir(parents=True)
        shutil.copyfile(fixture_image['path'], runtime_home / 'lib/modules')
        assert binding(runtime_home / 'lib/modules')['sha256'] == fixture_image['sha256']
        database = runtime_home / 'lib/tzdb.dat'
        run([jdk / 'bin/java.exe', '-Xmx128m', '-cp', classes, 'build.tools.tzdb.TzdbZoneRulesCompiler',
             '-srcdir', tzdata, '-dstfile', database, *TZFILES], 'build-database-' + suffix)
        summary = binary_summary(database)
        assert summary['versions'] == [version] and summary['regionCount'] > 600
        class_files = {str(path.relative_to(classes)): binding(path)['sha256'] for path in sorted(classes.rglob('*.class'))}
        assert class_files
        builds.append(dict(runtimeTzdb=binding(database), binarySummary=summary, compilerClassCount=len(class_files),
                           compilerClasses=class_files, generatedSources=[binding(path) for path in generated_sources]))
    assert builds[0]['runtimeTzdb']['sha256'] == builds[1]['runtimeTzdb']['sha256']
    assert builds[0]['compilerClasses'] == builds[1]['compilerClasses']
    assert builds[0]['binarySummary'] == builds[1]['binarySummary']

    reference_source = out / 'TzdbReference.java'
    with reference_source.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(REFERENCE)
    reference_classes = out / 'reference-classes'
    run([jdk / 'bin/javac.exe', *EXPORTS, '-source', '17', '-target', '17', '-encoding', 'UTF-8',
         '-d', reference_classes, reference_source], 'compile-reference')
    results = []
    for suffix in ('a', 'b'):
        home = out / ('build-' + suffix) / 'runtime-home'
        result = json.loads(run([jdk / 'bin/java.exe', '--limit-modules', 'java.base', *EXPORTS,
                                '-Xmx32m', '-Duser.timezone=UTC', '-Djava.home=' + str(home),
                                '-cp', reference_classes, 'TzdbReference', 'present', home, version],
                               'actual-consumers-' + suffix))
        assert result['status'] == 'passed' and result['tzdataVersion'] == version
        assert result['modernZoneIds'] == builds[0]['binarySummary']['regionCount']
        assert sorted(p.relative_to(home).as_posix() for p in home.rglob('*') if p.is_file()) == ['lib/modules', 'lib/tzdb.dat']
        results.append(result)
    assert results[0] == results[1]
    missing = out / 'missing-runtime-home'
    (missing / 'lib').mkdir(parents=True)
    shutil.copyfile(fixture_image['path'], missing / 'lib/modules')
    rejected = []
    for mode in ('missing-legacy', 'missing-modern'):
        result = json.loads(run([jdk / 'bin/java.exe', '--limit-modules', 'java.base', *EXPORTS,
                                '-Xmx32m', '-Duser.timezone=UTC', '-Djava.home=' + str(missing),
                                '-cp', reference_classes, 'TzdbReference', mode, missing], mode))
        assert result['status'] == 'passed' and result['mode'] == mode
        rejected.append(result)
    for original in original_files:
        pinned(original)
    for row in inputs.values():
        assert binding(row['path']) == row
    report = dict(schema=1, status='built_source_tzdb_with_host_consumer_validation', sourceCommit=PIN,
                  tzdataVersion=version, outputDirectory=str(out), runtimeTzdb=builds[0]['runtimeTzdb'],
                  independentBuildTzdb=builds[1]['runtimeTzdb'], binarySummary=builds[0]['binarySummary'],
                  independentlyCompiledCompilersIdentical=True, independentlyBuiltDatabasesIdentical=True,
                  compilerSourceCount=6, tzdataSourceCount=len(TZFILES), tzdataSourceNames=TZFILES,
                  packageRewrite='package java.time.zone; -> package build.tools.tzdb; (CopyInterimTZDB.gmk)',
                  builds=builds, legalFiles=[binding(path) for path in sorted(legal.iterdir())],
                  sourceSnapshots=snapshots, hostConsumerReference=results[0], hostMissingDataReferences=rejected,
                  fixtureModuleImage=fixture_image, fixtureJavaHomeFiles=['lib/modules', 'lib/tzdb.dat'],
                  fixtureModuleImageSourceBuilt=True, hostTzdbCopied=False, hostClassesCopied=False,
                  inputs=list(inputs.values()), commands=commands, consoleTested=False, nativePlay=False,
                  scope='Source-built TZDB data only. Host OpenJDK17 ZoneInfoFile, TimeZone, and ZoneRulesProvider read the generated file under an isolated java.home at 32MiB. All region rules decode, winter/summer offsets agree, and UTC/Rome/New_York transitions pass. No PS4 execution or game claim; no runtime image or native VM was changed.')
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(status=report['status'], report=str(report_path), runtimeTzdb=report['runtimeTzdb'],
                          binarySummary=report['binarySummary'], hostConsumerReference=report['hostConsumerReference'])))


if __name__ == '__main__':
    main()
