/* AliLauncher, created and maintained by AliHashemYT. PC test of receipt25.hpp: the real receipt written by
 * Official25Install (argv[1]) must parse; every rejection rule is exercised. Host only. */
#include "receipt25.hpp"
#include <string.h>
#include <stdint.h>
#include "file_hash.hpp"
#include <stdio.h>
#include <fstream>
#include <sstream>
static int checks;
static void check(bool ok, const char* what) { ++checks; if (!ok) { fprintf(stderr, "RECEIPT25_REFERENCE_FAILED check=%d %s\n", checks, what); exit(2); } }
static const char* orbis[] = {"/app0/game263/lwjgl-orbis-game-3.4.3.jar", "/app0/game263/lwjgl-openal-orbis-game-3.4.3.jar",
    "/app0/game263/lwjgl-opengl-orbis-game-3.4.3.jar", "/app0/game263/lwjgl-vma-orbis-game-3.4.3.jar", "/app0/game263/lwjgl-vulkan-orbis-3.4.3.jar"};
static const std::string SHA(64, 'a');
static std::string base() {
    return "schema=1\nversion=26.4\nmetadataSha1=3a6156214e8e872d28b5b9e8a0ec6d668db7508c\nversionType=release\nassetIndex=36\nassetsDir=/data/ps4java/port263/content/assets\n"
           "input=42626456:" + SHA + ":/data/ps4java/port25/content/versions/26.4/client.jar\n"
           "input=626816:" + SHA + ":/data/ps4java/port263/content/assets/indexes/36.json\n"
           "classpath=/data/ps4java/port25/content/versions/26.4/client.jar\nclasspath=/app0/game263/lwjgl-orbis-game-3.4.3.jar\n";
}
static int parse(const std::string& text, const char* version = "26.4") { Receipt25 r; return ali25_parse_receipt(text.c_str(), version, orbis, 5, r); }
static std::string replace(std::string s, const std::string& a, const std::string& b) { size_t p = s.find(a); check(p != std::string::npos, a.c_str()); return s.replace(p, a.size(), b); }
int main(int argc, char** argv) {
    check(parse(base()) == 0, "base");
    if (argc > 1) {
        std::ifstream f(argv[1], std::ios::binary); std::stringstream ss; ss << f.rdbuf(); std::string real = ss.str();
        Receipt25 r; int code = ali25_parse_receipt(real.c_str(), "26.4", orbis, 5, r);
        printf("real receipt: code=%d inputs=%zu classpath=%zu assetIndex=%s\n", code, r.inputs.size(), r.classpath.size(), r.assetIndex.c_str());
        check(code == 0 && r.inputs.size() > 40 && r.classpath.size() > 40 && r.assetIndex == "36", "real receipt");
        check(r.classpath[0] == "/data/ps4java/port25/content/versions/26.4/client.jar", "client first");
        int orbisCount = 0; for (auto& c : r.classpath) for (auto o : orbis) if (c == o) ++orbisCount;
        check(orbisCount == 5, "all five Orbis LWJGL jars on the classpath");
        check(parse(real, "26.3") == EACCES, "receipt for another version");
        if (argc > 2) {   /* argv[2]: host folder standing in for "/" (the PC test install root). */
            unsigned hashed = 0;
            for (auto& in : r.inputs) { uint64_t seen = 0; std::string host = std::string(argv[2]) + in.path;
                int code = ps4java_entry_file_hash(host.c_str(), in.bytes, in.sha.c_str(), &seen);
                if (code) fprintf(stderr, "hash failed %d %s\n", code, in.path.c_str()); check(code == 0, "input hash"); ++hashed; }
            printf("real receipt: all %u inputs hashed with the game25.bin hasher\n", hashed);
        }
    }
    check(parse(base(), "../26.4") == EINVAL, "bad selected version");
    check(parse(replace(base(), "schema=1", "schema=2")) == EPROTO, "schema");
    check(parse(base() + "schema=1\n") == EPROTO, "repeated key");
    check(parse(replace(base(), "versionType=release", "versionType=old_beta")) == EPROTO, "other version type");
    check(parse(replace(base(), "versionType=release", "versionType=")) == EPROTO, "empty version type");
    { Receipt25 r; check(ali25_parse_receipt(base().c_str(), "26.4", orbis, 5, r) == 0 && r.versionType == "release", "release");
      check(ali25_parse_receipt(replace(replace(base(), "version=26.4", "version=26.4.1-rc-3"), "versionType=release", "versionType=snapshot").c_str(), "26.4.1-rc-3", orbis, 5, r) == 0
          && r.versionType == "snapshot" && r.version == "26.4.1-rc-3", "snapshot"); }
    check(parse(replace(base(), "assetsDir=/data/ps4java/port263/content/assets", "assetsDir=/data/ps4java/port263/content/assets/../x")) == EPROTO, "assets dir");
    check(parse(replace(base(), "assetIndex=36", "assetIndex=../36")) == EPROTO, "asset index id");
    check(parse(replace(base(), "assetIndex=36", "assetIndex=37")) == EPROTO, "asset index not hashed");
    check(parse(base() + "extra=1\n") == EPROTO, "unknown key");
    check(parse(base() + "garbage\n") == EPROTO, "no equals");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port25/content/versions/26.4/client.jar\n") == EPROTO, "duplicate input");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port25/content/../../etc/x.jar\n") == EPROTO, "dot-dot input");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port25/content//x.jar\n") == EPROTO, "empty segment");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/launcher/v1/x.jar\n") == EACCES, "input outside roots");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port25/content/x.so\n") == EACCES, "non-jar content");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port263/content/assets/indexes/sub/36.json\n") == EACCES, "nested index");
    check(parse(base() + "input=1:" + SHA + ":/data/ps4java/port25/content/a b.jar\n") == EPROTO, "space in path");
    check(parse(base() + "input=0:" + SHA + ":/data/ps4java/port25/content/y.jar\n") == EPROTO, "zero size");
    check(parse(base() + "input=999999999999:" + SHA + ":/data/ps4java/port25/content/y.jar\n") == EPROTO, "size cap");
    check(parse(base() + "input=1:" + std::string(64, 'A') + ":/data/ps4java/port25/content/y.jar\n") == EPROTO, "uppercase sha");
    check(parse(base() + "input=1:abc:/data/ps4java/port25/content/y.jar\n") == EPROTO, "short sha");
    check(parse(base() + "input=x1:" + SHA + ":/data/ps4java/port25/content/y.jar\n") == EPROTO, "non-digit size");
    check(parse(base() + "classpath=/data/ps4java/port25/content/not-hashed.jar\n") == EACCES, "unhashed classpath");
    check(parse(base() + "classpath=/app0/game263/boot.jar\n") == EACCES, "263 boot jar not allowed");
    check(parse(base() + "classpath=/app0/game263/lwjgl-orbis-game-3.4.3.jar\n") == EPROTO, "duplicate classpath");
    check(parse(replace(base(), "classpath=/data/ps4java/port25/content/versions/26.4/client.jar\nclasspath=/app0/game263/lwjgl-orbis-game-3.4.3.jar\n", "")) == EPROTO, "no classpath");
    {   std::string many = base(); for (int i = 0; i < 520; ++i) many += "input=1:" + SHA + ":/data/ps4java/port25/content/m" + std::to_string(i) + ".jar\n";
        check(parse(many) == E2BIG, "input cap"); }
    check(parse("") == EPROTO, "empty");
    check(parse(replace(base(), "\n", "\r\n")) == 0, "CRLF first line tolerated");
    printf("RECEIPT25_REFERENCE_PASSED checks=%d hostOnly=true\n", checks);
    return 0;
}
