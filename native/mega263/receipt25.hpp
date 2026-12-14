/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63 game25.bin: parse and check game25-receipt.ini, written by the launcher's
 * Official25Install after it verified every Mojang download (TLS + sha1).
 * game25.bin then re-hashes every input (sha256) before Java starts. Trust model: the receipt's
 * hashes come from the launcher's TLS + sha1 verified install, so they catch corruption and
 * partial installs, not a local attacker who can rewrite /data (the same trust as every Java 17
 * instance's mods and content). Package-pinned hashes were rejected on purpose: they broke fresh
 * 26.3 installs when Mojang republished its metadata. The receipt cannot point outside the two
 * content roots, and every classpath entry is either a hashed input or one of the Orbis LWJGL
 * jars whose hashes are compiled into the binary. Header-only so it is unit-tested on the PC. */
#pragma once
#include <string>
#include <vector>
#include <string.h>
#include <errno.h>
#include <stdlib.h>

struct Receipt25Input { std::string path; unsigned long long bytes; std::string sha; };
struct Receipt25 { std::string version, assetIndex, assetsDir; std::vector<Receipt25Input> inputs; std::vector<std::string> classpath; };

static const char* const ali25_content_root = "/data/ps4java/port25/content/";
static const char* const ali25_index_root = "/data/ps4java/port263/content/assets/indexes/";
static const char* const ali25_assets_dir = "/data/ps4java/port263/content/assets";

static bool ali25_starts(const std::string& s, const char* prefix) { return s.compare(0, strlen(prefix), prefix) == 0; }
static bool ali25_ends(const std::string& s, const char* suffix) { size_t n = strlen(suffix); return s.size() >= n && s.compare(s.size() - n, n, suffix) == 0; }

/* Absolute path made of [A-Za-z0-9._+-] segments, no empty / "." / ".." segment. */
static bool ali25_safe_path(const std::string& p) {
    if (p.size() < 2 || p.size() > 400 || p[0] != '/') return false;
    size_t start = 1;
    for (size_t i = 1; i <= p.size(); ++i) {
        if (i == p.size() || p[i] == '/') {
            std::string part = p.substr(start, i - start);
            if (part.empty() || part == "." || part == "..") return false;
            start = i + 1;
        } else {
            char c = p[i];
            if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-' || c == '+')) return false;
        }
    }
    return true;
}
static bool ali25_version_ok(const std::string& v) {
    if (v.empty() || v.size() > 32 || v[0] < '0' || v[0] > '9' || v.find("..") != std::string::npos) return false;
    for (char c : v) if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-')) return false;
    return true;
}
static bool ali25_sha_ok(const std::string& s) {
    if (s.size() != 64) return false;
    for (char c : s) if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
    return true;
}

/* orbis: the /app0 LWJGL jars allowed on the classpath (their hashes are compiled in). */
static int ali25_parse_receipt(const char* text, const char* version, const char* const* orbis, size_t orbisCount, Receipt25& out) {
    out = Receipt25();
    if (!text || !version || !ali25_version_ok(version)) return EINVAL;
    unsigned seen = 0; size_t classpathBytes = 0;
    for (const char* p = text; *p;) {
        const char* end = strchr(p, '\n');
        std::string line(p, end ? size_t(end - p) : strlen(p));
        if (!line.empty() && line.back() == '\r') line.pop_back();
        p = end ? end + 1 : p + strlen(p);
        if (line.empty()) continue;
        size_t eq = line.find('=');
        if (eq == std::string::npos || eq == 0) return EPROTO;
        std::string key = line.substr(0, eq), value = line.substr(eq + 1);
        unsigned bit = key == "schema" ? 1 : key == "version" ? 2 : key == "metadataSha1" ? 4 : key == "versionType" ? 8 : key == "assetIndex" ? 16 : key == "assetsDir" ? 32 : 0;
        if (bit) {
            if (seen & bit) return EPROTO;
            seen |= bit;
            if (bit == 1 && value != "1") return EPROTO;
            if (bit == 2 && value != version) return EACCES;
            if (bit == 8 && value != "release") return EPROTO;
            if (bit == 16) { if (value.empty() || value.size() > 32 || value.find("..") != std::string::npos) return EPROTO; for (char c : value) if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-')) return EPROTO; out.assetIndex = value; }
            if (bit == 32) { if (value != ali25_assets_dir) return EPROTO; out.assetsDir = value; }
            continue;
        }
        if (key == "input") {
            size_t a = value.find(':'), b = a == std::string::npos ? a : value.find(':', a + 1);
            if (b == std::string::npos) return EPROTO;
            std::string bytes = value.substr(0, a), sha = value.substr(a + 1, b - a - 1), path = value.substr(b + 1);
            if (bytes.empty() || bytes.size() > 10) return EPROTO;
            for (char c : bytes) if (c < '0' || c > '9') return EPROTO;
            unsigned long long n = strtoull(bytes.c_str(), nullptr, 10);
            if (n == 0 || n > 512ULL * 1024 * 1024 || !ali25_sha_ok(sha) || !ali25_safe_path(path)) return EPROTO;
            bool content = ali25_starts(path, ali25_content_root) && ali25_ends(path, ".jar");
            bool index = ali25_starts(path, ali25_index_root) && ali25_ends(path, ".json") && path.find('/', strlen(ali25_index_root)) == std::string::npos;
            if (!content && !index) return EACCES;
            for (const auto& i : out.inputs) if (i.path == path) return EPROTO;
            if (out.inputs.size() >= 512) return E2BIG;
            out.inputs.push_back({path, n, sha});
            continue;
        }
        if (key == "classpath") {
            if (!ali25_safe_path(value) || !ali25_ends(value, ".jar")) return EPROTO;
            bool allowed = false;
            for (size_t i = 0; i < orbisCount; ++i) if (value == orbis[i]) allowed = true;
            for (const auto& i : out.inputs) if (i.path == value) allowed = true;
            if (!allowed) return EACCES;
            for (const auto& c : out.classpath) if (c == value) return EPROTO;
            classpathBytes += value.size() + 1;
            if (out.classpath.size() >= 512 || classpathBytes > 48 * 1024) return E2BIG;
            out.classpath.push_back(value);
            continue;
        }
        return EPROTO;
    }
    if ((seen & 63) != 63 || out.inputs.empty() || out.classpath.empty()) return EPROTO;
    std::string indexPath = std::string(ali25_index_root) + out.assetIndex + ".json";
    bool indexHashed = false;
    for (const auto& i : out.inputs) if (i.path == indexPath) indexHashed = true;
    if (!indexHashed) return EPROTO;
    out.version = version;
    return 0;
}
