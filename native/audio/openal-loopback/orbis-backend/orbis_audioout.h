// PS4 Java project. GNU Library General Public License v2 or later.
#pragma once
#include "alc/backends/base.h"

struct OrbisAudioOutBackendFactory final : BackendFactory {
    bool init() final;
    bool querySupport(BackendType type) final;
    std::vector<std::string> enumerate(BackendType type) final;
    BackendPtr createBackend(DeviceBase *device, BackendType type) final;
    static BackendFactory &getFactory();
};
