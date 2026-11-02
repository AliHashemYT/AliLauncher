"""Compile against target modules; exercise real streaming framing on host Zero-like interpretation."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
JDK = ROOT / '.deps/jdk-17.0.16+8'

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def main():
    target = ROOT / 'artifacts/http-response-reference-v1.json'
    assert not target.exists()
    out = Path('D:/PS4-Java-Builds/http-response-reference-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = [binding(__file__), binding(HERE / 'Ps4HttpResponse.java'), binding(HERE / 'HttpResponseReference.java')]
    imagep = ROOT / 'artifacts/java-ec-image-v1.json'
    image = json.loads(imagep.read_text())
    inputs.append(binding(imagep))
    for row in image['moduleArchives'].values():
        assert binding(row['path']) == row
        inputs.append(row)
    environment = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        environment.pop(key, None)
    commands = []
    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=out, env=environment, capture_output=True, text=True, timeout=60)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr)
        commands.append(dict(command=command, exitCode=result.returncode, log=binding(log)))
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', Path(image['outputDirectory']) / 'final-jmods', '--add-modules', 'java.base', '-source', '17', '-target', '17', '-XDstringConcat=inline', '-d', out / 'classes', HERE / 'Ps4HttpResponse.java', HERE / 'HttpResponseReference.java'], 'compile-target-http')
    output = run([JDK / 'bin/java.exe', '-Xint', '-Xms8m', '-Xmx64m', '--limit-modules', 'java.base', '-cp', out / 'classes', 'HttpResponseReference'], 'execute-streaming-reference')
    match = re.fullmatch(r'HTTP_RESPONSE_CHECKS ([0-9]+)\s*', output)
    assert match and int(match[1]) >= 200
    run([JDK / 'bin/jar.exe', '--create', '--date', '2026-07-21T00:00:00Z', '--file', out / 'ps4-http-response.jar', '-C', out / 'classes', 'Ps4HttpResponse.class', '-C', out / 'classes', 'Ps4HttpResponse$Reader.class'], 'package-http-component')
    for name in ('java.exe', 'javac.exe', 'jar.exe'):
        inputs.append(binding(JDK / 'bin' / name))
    for row in inputs:
        assert binding(row['path']) == row
    value = dict(schema=1, status='passed_bounded_streaming_http_response_host_reference', checks=int(match[1]),
        outputDirectory=str(out), componentJar=binding(out / 'ps4-http-response.jar'), targetModulesCompiled=True,
        targetJavaBaseExecuted=False, hostInterpreterOnly=True, networkConnectionsMade=False,
        credentialsUsed=False, includedInGpu153=False, consoleTested=False, nativePlay=False,
        inputFragmentWidths=[1, 2, 7, 8192], metadataBytesLimit=32768, lineBytesLimit=8192, headerAndTrailerFieldsLimit=128,
        chunkCountLimit=4096, streamingBufferBytes=8192,
        framingCases=['content_length', 'chunked_with_extensions_and_discarded_trailers', 'clean_transport_eof', 'interim_statuses', 'bodyless_statuses', 'redirect_and_error_status_returned_without_follow'],
        rejectedCases=['ambiguous_or_duplicate_framing', 'overflow', 'invalid_lines_fields_chunks', 'truncated_content_length_and_chunks', 'metadata_body_chunk_bounds', 'unsupported_compression', 'protocol_upgrade', 'transport_and_staging_failures'],
        inputs=inputs, commands=commands,
        scope='Streaming parser target-module compilation and interpreted host byte-stream tests only. Caller owns deadline/cancellation, verified TLS EOF, request method, response status policy, staged-file discard/publish, hashes and redirects. Not a PS4 HTTP/download/authentication result.')
    target.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], checks=value['checks'], report=str(target))))

if __name__ == '__main__':
    main()
