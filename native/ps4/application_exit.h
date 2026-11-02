#pragma once
#include <orbis/Sysmodule.h>
#include <orbis/SystemService.h>

// The OpenOrbis libc _exit path can raise SIGSYS on PS4. Ask the shell to
// terminate while the display is intact. Show returned errors and stay alive
// for PS-menu close instead of falling through to libc exit.
struct ApplicationExit {
    int moduleCode = -1;
    void initialize() {
        moduleCode = static_cast<int>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE));
    }
    int request() const {
        if (moduleCode != 0) return moduleCode;
        return sceSystemServiceLoadExec("exit", nullptr);
    }
};
