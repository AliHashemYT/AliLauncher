#include "orbis_properties.h"
#include "orbis_io.h"
#include "java_props.h"
#include <errno.h>
#include <stddef.h>
#include <stdatomic.h>
#include <string.h>

/* Scalar and bounded-string interfaces only; avoid the SDK's incompatible
 * utsname/passwd layouts and process-wide locale mutation during bootstrap. */
extern char* getcwd(char*, size_t);
extern int sysctlbyname(const char*, void*, size_t*, const void*, size_t);

static atomic_flag properties_lock = ATOMIC_FLAG_INIT;
static java_props_t properties;
static Ps4jvmPropertiesReport state = {.schema = 1};
static char home_path[1024], temporary_path[1024], working_path[1024];
static char configured_name[128], configured_language[9], configured_country[4];
static char kernel_release[128];
static const uint64_t guard = UINT64_C(0xAED411C5782B90F3);

static void lock_properties(void) {
    while (atomic_flag_test_and_set_explicit(&properties_lock, memory_order_acquire)) { }
}
static void unlock_properties(void) {
    atomic_flag_clear_explicit(&properties_lock, memory_order_release);
}
static char* mutable_literal(const char* text) { return (char*)text; }

static int copy_utf8(const char* text, char* target, size_t bytes) {
    size_t length = 0, i = 0;
    if (!text || !bytes) return EINVAL;
    while (length < bytes && text[length]) ++length;
    if (length == bytes) return ENAMETOOLONG;
    while (i < length) {
        const unsigned char first = (unsigned char)text[i++];
        uint32_t value;
        unsigned continuation;
        if (first < 0x80) { if (first < 0x20 || first == 0x7f) return EILSEQ; continue; }
        if (first >= 0xc2 && first <= 0xdf) { value = first & 31; continuation = 1; }
        else if (first >= 0xe0 && first <= 0xef) { value = first & 15; continuation = 2; }
        else if (first >= 0xf0 && first <= 0xf4) { value = first & 7; continuation = 3; }
        else return EILSEQ;
        if (length - i < continuation) return EILSEQ;
        for (unsigned j = 0; j < continuation; ++j) {
            const unsigned char next = (unsigned char)text[i++];
            if ((next & 0xc0) != 0x80) return EILSEQ;
            value = (value << 6) | (next & 63);
        }
        if ((continuation == 1 && value < 0x80) || (continuation == 2 && value < 0x800) ||
            (continuation == 3 && value < 0x10000) || value > 0x10ffff ||
            (value >= 0xd800 && value <= 0xdfff)) return EILSEQ;
    }
    memcpy(target, text, length + 1);
    return 0;
}
static int absolute_path(const char* text, char* target, size_t bytes) {
    int code = copy_utf8(text, target, bytes);
    if (code) return code;
    if (target[0] != '/') return EINVAL;
    const size_t length = strlen(target);
    if (length > 1 && target[length - 1] == '/') return EINVAL;
    for (size_t i = 1; i < length;) {
        size_t end = i;
        while (end < length && target[end] != '/') ++end;
        if (end == i || (end - i == 1 && target[i] == '.') ||
            (end - i == 2 && target[i] == '.' && target[i + 1] == '.')) return EINVAL;
        i = end + 1;
    }
    return 0;
}
static int directory(const char* path) {
    Ps4jvmIoStat metadata;
    errno = 0;
    const int result = ps4jvm_io_stat(path, &metadata);
    if (result) return errno > 0 ? errno : EIO;
    return (metadata.st_mode & 0170000) == 0040000 ? 0 : ENOTDIR;
}
static int locale_part(const char* text, char* output, size_t bytes, int region) {
    int code = copy_utf8(text, output, bytes);
    if (code) return code;
    const size_t length = strlen(output);
    if (region) {
        if (length && length != 2 && length != 3) return EINVAL;
        for (size_t i = 0; i < length; ++i)
            if (length == 2 ? (output[i] < 'A' || output[i] > 'Z') :
                              (output[i] < '0' || output[i] > '9')) return EINVAL;
    } else {
        if (length < 2 || length > 8) return EINVAL;
        for (size_t i = 0; i < length; ++i) if (output[i] < 'a' || output[i] > 'z') return EINVAL;
    }
    return 0;
}
static void observe_platform(Ps4jvmPropertiesReport* output) {
    struct { uint64_t before; char text[1024]; uint64_t after; } cwd;
    struct { uint64_t before; char text[128]; uint64_t after; } release;
    struct { uint64_t before; size_t bytes; uint64_t after; } length;
    memset(&cwd, 0xa5, sizeof(cwd)); cwd.before = cwd.after = guard;
    memset(&release, 0xa5, sizeof(release)); release.before = release.after = guard;
    length.before = length.after = guard; length.bytes = sizeof(release.text);
    errno = 0;
    char* cwd_result = getcwd(cwd.text, sizeof(cwd.text));
    const int cwd_errno = errno;
    output->canaries_intact = cwd.before == guard && cwd.after == guard;
    if (!output->canaries_intact) output->cwd_code = EFAULT;
    else if (!cwd_result) output->cwd_code = cwd_errno > 0 ? cwd_errno : EIO;
    else if (cwd_result != cwd.text) output->cwd_code = EPROTO;
    else output->cwd_code = absolute_path(cwd.text, output->observed_working_directory,
                                          sizeof(output->observed_working_directory));
    if (output->cwd_code) output->observed_working_directory[0] = 0;
    errno = 0;
    const int release_result = sysctlbyname("kern.osrelease", release.text, &length.bytes, NULL, 0);
    const int release_errno = errno;
    const int release_canaries = release.before == guard && release.after == guard &&
                                 length.before == guard && length.after == guard;
    output->canaries_intact = output->canaries_intact && release_canaries;
    if (!release_canaries) output->release_code = EFAULT;
    else if (release_result) output->release_code = release_errno > 0 ? release_errno : EIO;
    else if (!length.bytes || length.bytes > sizeof(release.text) || release.text[length.bytes - 1] != 0)
        output->release_code = EPROTO;
    else output->release_code = copy_utf8(release.text, output->observed_kernel_release,
                                          sizeof(output->observed_kernel_release));
    if (!output->release_code && !output->observed_kernel_release[0]) output->release_code = ERANGE;
    for (size_t i = 0; !output->release_code && output->observed_kernel_release[i]; ++i)
        if ((unsigned char)output->observed_kernel_release[i] > 0x7f) output->release_code = EILSEQ;
    if (output->release_code) output->observed_kernel_release[0] = 0;
    output->kernel_release_available = output->release_code == 0;
}

int ps4jvm_configure_properties(const Ps4jvmPropertiesConfig* config) {
    char home[1024] = {0}, temporary[1024] = {0}, working[1024] = {0};
    char name[128] = {0}, language[9] = {0}, country[4] = {0};
    Ps4jvmPropertiesReport candidate = {0};
    int code = 0;
    if (!config) return EINVAL;
    lock_properties();
    if (state.frozen) { unlock_properties(); return EPERM; }
    if (!(code = absolute_path(config->home_directory, home, sizeof(home))) &&
        !(code = absolute_path(config->temporary_directory, temporary, sizeof(temporary))) &&
        !(code = copy_utf8(config->user_name ? config->user_name : "?", name, sizeof(name))) &&
        !(code = locale_part(config->language ? config->language : "en", language, sizeof(language), 0)) &&
        !(code = locale_part(config->country ? config->country : "", country, sizeof(country), 1))) {
        candidate.schema = 1;
        observe_platform(&candidate);
        if (!candidate.canaries_intact) code = EFAULT;
        else if (config->working_directory) code = absolute_path(config->working_directory, working, sizeof(working));
        else if (candidate.cwd_code) code = candidate.cwd_code;
        else memcpy(working, candidate.observed_working_directory, sizeof(working));
        if (!code) code = directory(home);
        if (!code) code = directory(temporary);
        if (!code) code = directory(working);
        if (!code && !name[0]) code = EINVAL;
    }
    if (code) { state.configuration_code = code; unlock_properties(); return code; }
    memcpy(home_path, home, sizeof(home)); memcpy(temporary_path, temporary, sizeof(temporary));
    memcpy(working_path, working, sizeof(working)); memcpy(configured_name, name, sizeof(name));
    memcpy(configured_language, language, sizeof(language)); memcpy(configured_country, country, sizeof(country));
    memcpy(kernel_release, candidate.observed_kernel_release, sizeof(kernel_release));
    memset(&properties, 0, sizeof(properties));
    properties.os_name = mutable_literal("Orbis"); properties.os_arch = mutable_literal("amd64");
    properties.os_version = kernel_release[0] ? kernel_release : mutable_literal("unknown");
#ifdef JDK_ARCH_ABI_PROP_NAME
    properties.sun_arch_abi = mutable_literal(JDK_ARCH_ABI_PROP_NAME);
#endif
    properties.tmp_dir = temporary_path; properties.user_dir = working_path;
    properties.user_home = home_path; properties.user_name = configured_name;
    properties.file_separator = mutable_literal("/"); properties.path_separator = mutable_literal(":");
    properties.line_separator = mutable_literal("\n");
    properties.encoding = properties.sun_jnu_encoding = mutable_literal("UTF-8");
    properties.sun_stdout_encoding = properties.sun_stderr_encoding = mutable_literal("UTF-8");
    properties.unicode_encoding = mutable_literal("UnicodeLittle"); properties.cpu_endian = mutable_literal("little");
    properties.data_model = mutable_literal("64");
    properties.format_language = properties.display_language = configured_language;
    if (configured_country[0]) properties.format_country = properties.display_country = configured_country;
#ifdef _BSDONLY_SOURCE
    properties.java_net_preferIPv4Stack = mutable_literal("true");
#endif
    candidate.configured = 1; candidate.configuration_code = 0;
    candidate.user_dir_configured = config->working_directory != NULL;
    candidate.user_name_configured = config->user_name != NULL;
    candidate.locale_configured = config->language != NULL || config->country != NULL;
    state = candidate;
    unlock_properties();
    return 0;
}

int ps4jvm_get_properties_report(Ps4jvmPropertiesReport* report) {
    if (!report) return EINVAL;
    lock_properties(); *report = state; unlock_properties(); return 0;
}

java_props_t* GetJavaProperties(JNIEnv* env) {
    lock_properties();
    if (!state.configured) {
        state.configuration_code = EINVAL;
        unlock_properties();
        if (env) JNU_ThrowByName(env, "java/lang/IllegalStateException", "Orbis platform properties were not configured");
        return NULL;
    }
    state.frozen = 1;
    unlock_properties();
    return &properties;
}

jstring GetStringPlatform(JNIEnv* env, nchar* text) { return JNU_NewStringPlatform(env, text); }
