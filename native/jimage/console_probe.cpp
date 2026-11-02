// Reads real Java class bytes only; never defines a class or starts a VM.
#include "console_probe.h"
#include "../openjdk/orbis_file_stat.h"
#include "image_fixture.h"
#include <jimage.hpp>
#include <string.h>
extern "C" int ps4jvm_image_probe(Ps4jvmImageReport* report) {
    if (!report) return -22;
    *report = {};
    report->resource_bytes = report->read_bytes = -1;
    report->stat_code = ps4jvm_regular_file_size("/app0/fixtures/java-base.modules", &report->image_bytes);
    if (report->stat_code || report->image_bytes != ps4jvm_fixture_image_bytes) return 1;
    ++report->completed_cases;
    int64_t missing_bytes = -1;
    report->missing_code = ps4jvm_regular_file_size("/app0/fixtures/absent-probe-file", &missing_bytes);
    if (!report->missing_code || missing_bytes != -1) return 2;
    ++report->completed_cases;
    JImageFile* image = JIMAGE_Open("/app0/fixtures/java-base.modules", &report->image_code);
    if (!image) return 3;
    ++report->completed_cases;
    const jlong location = JIMAGE_FindResource(image, "java.base", "9.0", "java/lang/Object.class", &report->resource_bytes);
    unsigned char actual[sizeof(ps4jvm_fixture_object)] = {};
    if (location && report->resource_bytes == sizeof(actual)) {
        report->read_bytes = JIMAGE_GetResource(image, location, reinterpret_cast<char*>(actual), sizeof(actual));
        report->bytes_match = report->read_bytes == sizeof(actual) &&
                              memcmp(actual, ps4jvm_fixture_object, sizeof(actual)) == 0;
    }
    JIMAGE_Close(image);
    if (!report->bytes_match) return 4;
    ++report->completed_cases;
    return 0;
}
