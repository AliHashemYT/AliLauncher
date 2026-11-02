#pragma once
#include <orbis/libkernel.h>
#include <fcntl.h>
#include <stdio.h>
#include <errno.h>

// Sandboxed homebrew sees /usbX; applications with global filesystem access
// may see /mnt/usbX. Probe both layouts without changing credentials.
// Only marker reads precede the project-owned write check.
struct DiagnosticUsb {
    static constexpr int slots = 8;
    static constexpr int count = 2 * slots;
    int selected = -1;
    int codes[count] = {};
    int mountCodes[count] = {};
    int markerCodes[count] = {};
    int stdioCodes[count] = {};
    const char* phases[count] = {};
    int sandbox = -1;

    static void mountPath(char* destination, size_t size, int candidate) {
        snprintf(destination, size, candidate < slots ? "/usb%d" : "/mnt/usb%d", candidate % slots);
    }

    void selectedMount(char* destination, size_t size) const {
        if (selected < 0) { if (size) destination[0] = 0; return; }
        mountPath(destination, size, selected);
    }

    bool discover() {
        selected = -1;
        sandbox = sceKernelIsInSandbox();
        for (int i = 0; i < count; ++i) {
            char mount[32]; mountPath(mount, sizeof(mount), i);
            char path[160];
            OrbisKernelStat info = {};
            mountCodes[i] = sceKernelStat(mount, &info);
            phases[i] = "MARKER";
            snprintf(path, sizeof(path), "%s/PS4-Java-Readme.txt", mount);
            int file = sceKernelOpen(path, O_RDONLY, 0);
            markerCodes[i] = file < 0 ? file : 0;
            if (file >= 0) sceKernelClose(file);
            // Compare libc and native visibility without changing any files.
            errno = 0;
            FILE* marker = fopen(path, "rb");
            stdioCodes[i] = marker ? 0 : (errno ? errno : EIO);
            const bool markerVisible = file >= 0 || marker != nullptr;
            if (marker) fclose(marker);
            if (!markerVisible) {
                codes[i] = markerCodes[i]; continue;
            }
            phases[i] = "DIRECTORY";
            snprintf(path, sizeof(path), "%s/ps4java", mount);
            int code = sceKernelMkdir(path, 0777);
            if (code != 0 && code != static_cast<int>(ORBIS_KERNEL_ERROR_EEXIST)) {
                codes[i] = code; continue;
            }
            phases[i] = "WRITE";
            snprintf(path, sizeof(path), "%s/ps4java/usb-write-probe.tmp", mount);
            file = sceKernelOpen(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
            if (file < 0) { codes[i] = file; continue; }
            const char probe[] = "PS4 diagnostic USB write check\n";
            const auto wrote = sceKernelWrite(file, probe, sizeof(probe) - 1);
            code = -1;
            if (wrote == sizeof(probe) - 1) {
                phases[i] = "SYNC";
                code = sceKernelFsync(file);
            }
            const int closed = sceKernelClose(file);
            if (code == 0 && closed != 0) code = closed;
            // Leave only a project-owned temporary file if unlink fails.
            sceKernelUnlink(path);
            codes[i] = code;
            if (code == 0) {
                phases[i] = "READY";
                if (selected < 0) selected = i;
            }
        }
        return selected >= 0;
    }
    bool path(char* destination, size_t size, const char* file) const {
        if (selected < 0) return false;
        char mount[32]; selectedMount(mount, sizeof(mount));
        const int result = snprintf(destination, size, "%s/ps4java/%s", mount, file);
        return result >= 0 && result < static_cast<int>(size);
    }
};
