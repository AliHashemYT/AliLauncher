#pragma once
#include <orbis/Sysmodule.h>

// Service imports in an ELF do not replace explicit platform initialization.
// Load each service before using it and keep its error for the diagnostic log.
struct PlatformServices {
    int video = -1, user = -1, pad = -1;
    void initialize(void (*record)(const char*, int)) {
        video = static_cast<int>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT));
        record("videoout module", video);
        user = static_cast<int>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_USER_SERVICE));
        record("user service module", user);
        pad = static_cast<int>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_PAD));
        record("pad module", pad);
    }
};
