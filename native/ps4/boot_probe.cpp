#include <orbis/libkernel.h>
#include <orbis/VideoOut.h>
#include <orbis/Pad.h>
#include <orbis/UserService.h>
#include <fcntl.h>
#include <stdint.h>
#include "usb_diagnostics.h"
#include "application_exit.h"
#include "platform_services.h"

// This control app intentionally reaches VideoOut before initializing Pad.
// Only display memory is allocated; no JVM, socket, thread or executable-map
// probes run here. Log writes use libkernel directly, including main entry.
namespace {
constexpr int width = 1280;
constexpr int height = 720;
constexpr size_t frameBytes = width * height * sizeof(uint32_t);
constexpr size_t directBytes = (2 * frameBytes + 0x1fffff) & ~size_t(0x1fffff);
int localLog = -1;
int usbLog = -1;
DiagnosticUsb usb;
ApplicationExit applicationExit;
PlatformServices services;
bool exitReturned=false;

size_t length(const char* text) {
    size_t result = 0;
    while (text[result]) ++result;
    return result;
}
void writeLog(const char* line) {
    const size_t bytes = length(line);
    if (localLog >= 0) sceKernelWrite(localLog, line, bytes);
    if (usbLog >= 0) sceKernelWrite(usbLog, line, bytes);
    if (bytes && line[bytes-1]=='\n') {
        if (localLog >= 0) sceKernelFsync(localLog);
        if (usbLog >= 0) sceKernelFsync(usbLog);
    }
}
void logCode(const char* stage, int32_t code) {
    char number[12];
    char* end = number + sizeof(number);
    char* cursor = end;
    uint32_t magnitude = code < 0 ? uint32_t(0) - static_cast<uint32_t>(code) : static_cast<uint32_t>(code);
    do { *--cursor = static_cast<char>('0' + magnitude % 10); magnitude /= 10; } while (magnitude);
    if (code < 0) *--cursor = '-';
    writeLog(stage);
    writeLog(" = ");
    if (localLog >= 0) sceKernelWrite(localLog, cursor, static_cast<size_t>(end - cursor));
    if (usbLog >= 0) sceKernelWrite(usbLog, cursor, static_cast<size_t>(end - cursor));
    writeLog("\n");
}
void initializeLogs() {
    sceKernelMkdir("/data/ps4java", 0777);
    localLog = sceKernelOpen("/data/ps4java/boot-probe.log", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (usb.discover()) {
        char path[160]; usb.path(path,sizeof(path),"boot-probe.log");
        usbLog=sceKernelOpen(path,O_WRONLY | O_CREAT | O_TRUNC,0666);
    }
    writeLog("MAIN ENTRY - PS4 Java Boot Control 1.06\n");
#ifdef PS4JAVA_EMULATOR_SMOKE
    writeLog("EMULATOR ONLY AUTOMATIC EXIT ENABLED\n");
#endif
    logCode("local log handle", localLog);
    logCode("filesystem sandbox",usb.sandbox);
    for(int i=0;i<DiagnosticUsb::count;++i) {
        char label[80], mount[32]; DiagnosticUsb::mountPath(mount,sizeof(mount),i); snprintf(label,sizeof(label),"%s mount stat",mount); logCode(label,usb.mountCodes[i]);
        snprintf(label,sizeof(label),"%s native marker",mount); logCode(label,usb.markerCodes[i]);
        snprintf(label,sizeof(label),"%s libc marker errno",mount); logCode(label,usb.stdioCodes[i]);
        snprintf(label,sizeof(label),"%s %s",mount,usb.phases[i]); logCode(label,usb.codes[i]);
    }
    logCode("USB log handle", usbLog);
}

// Original 5-by-7 bitmap capitals; drawing requires no external assets.
const uint8_t letters[26][7] = {
    {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
    {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17},{17,25,21,19,17,17,17},{14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4},{31,1,2,4,8,16,31}
};
void rectangle(uint32_t* pixels, int x, int y, int w, int h, uint32_t color) {
    for (int row = y; row < y + h && row < height; ++row)
        for (int column = x; column < x + w && column < width; ++column)
            if (row >= 0 && column >= 0) pixels[row * width + column] = color;
}
void text(uint32_t* pixels, int x, int y, const char* line, int scale, uint32_t color) {
    for (; *line; ++line, x += 6 * scale) {
        if (*line < 'A' || *line > 'Z') continue;
        const uint8_t* glyph = letters[*line - 'A'];
        for (int row = 0; row < 7; ++row)
            for (int column = 0; column < 5; ++column)
                if (glyph[row] & (1 << (4 - column)))
                    rectangle(pixels, x + column * scale, y + row * scale, scale, scale, color);
    }
}
void draw(uint32_t* pixels, int64_t frame, bool connected) {
    rectangle(pixels, 0, 0, width, height, 0xff092a21);
    const uint32_t colors[] = {0xffff3030, 0xffffff30, 0xff30ff30, 0xff30ffff, 0xff3030ff, 0xffff30ff};
    for (int index = 0; index < 6; ++index) rectangle(pixels, index * width / 6, 0, width / 6 + 1, 60, colors[index]);
    rectangle(pixels, 50, 100, 1180, 300, 0xff10553f);
    text(pixels, 130, 125, "BOOT OK", 24, 0xffffffff);
    text(pixels, 85, 320, "PACKAGE AND MAIN ENTRY PASSED", 6, 0xff90ffb0);
    text(pixels, 75, 440, "MINIMAL VIDEOOUT CONTROL TEST", 5, 0xffffffff);
    text(pixels, 75, 505, connected ? "PAD CONNECTED   CIRCLE TO EXIT" : "PAD UNAVAILABLE   USE PS BUTTON TO CLOSE", 4, connected ? 0xff90ffb0 : 0xffffd070);
    text(pixels, 75, 555, exitReturned ? "EXIT RETURNED USE PS MENU TO CLOSE" : "LOGS SAVED TO DATA AND USB WHEN PRESENT", 4, 0xff90b8a8);
    rectangle(pixels, 75, 630, 1130, 35, 0xff173d31);
    rectangle(pixels, 75 + static_cast<int>((frame * 7) % 1030), 630, 100, 35, 0xff90ffb0);
}

struct Display {
    int handle = -1;
    OrbisKernelEqueue queue = 0;
    off_t offset = 0;
    void* memory = nullptr;
    uint32_t* frames[2] = {};
    int current = 0;
    bool allocated = false;

    int open() {
        // Sequence and constants match OpenOrbis samples/_common/graphics.cpp.
        writeLog("CALL sceVideoOutOpen\n");
        handle = sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN, ORBIS_VIDEO_OUT_BUS_MAIN, 0, nullptr);
        logCode("sceVideoOutOpen", handle);
        if (handle < 0) return handle;
        int code = sceKernelCreateEqueue(&queue, "PS4 Java boot flip");
        logCode("sceKernelCreateEqueue", code);
        if (code < 0) return code;
        code = sceVideoOutAddFlipEvent(queue, handle, nullptr);
        logCode("sceVideoOutAddFlipEvent", code);
        if (code < 0) return code;
        code = sceKernelAllocateDirectMemory(0, sceKernelGetDirectMemorySize(), directBytes, 0x200000, 3, &offset);
        logCode("sceKernelAllocateDirectMemory", code);
        if (code < 0) return code;
        allocated = true;
        code = sceKernelMapDirectMemory(&memory, directBytes, 0x33, 0, offset, 0x200000);
        logCode("sceKernelMapDirectMemory", code);
        if (code < 0) return code;
        frames[0] = static_cast<uint32_t*>(memory);
        frames[1] = frames[0] + width * height;
        OrbisVideoOutBufferAttribute attribute = {};
        sceVideoOutSetBufferAttribute(&attribute, 0x80000000, 1, 0, width, height, width);
        code = sceVideoOutRegisterBuffers(handle, 0, reinterpret_cast<void**>(frames), 2, &attribute);
        logCode("sceVideoOutRegisterBuffers", code);
        if (code < 0) return code;
        code = sceVideoOutSetFlipRate(handle, 0);
        logCode("sceVideoOutSetFlipRate", code);
        return code;
    }
    int present(int64_t frame) {
        int code = sceVideoOutSubmitFlip(handle, current, ORBIS_VIDEO_OUT_FLIP_VSYNC, frame);
        if (code < 0) return code;
        for (int attempt = 0; attempt < 50; ++attempt) {
            OrbisVideoOutFlipStatus status = {};
            code = sceVideoOutGetFlipStatus(handle, &status);
            if (code < 0) return code;
            if (status.flipArg == frame) { current = 1 - current; return 0; }
            OrbisKernelEvent event = {};
            int count = 0;
            OrbisKernelUseconds timeout = 100000;
            sceKernelWaitEqueue(queue, &event, 1, &count, &timeout);
        }
        return -1; // Five-second bounded wait; preserve the last displayed frame.
    }
    void close() {
        if (handle >= 0) logCode("close video",sceVideoOutClose(handle));
        if (queue) logCode("delete queue",sceKernelDeleteEqueue(queue));
        if (memory) logCode("unmap display",sceKernelMunmap(memory, directBytes));
        if (allocated) logCode("release display memory",sceKernelReleaseDirectMemory(offset, directBytes));
    }
};

int openPad() {
    int code = scePadInit();
    logCode("scePadInit", code);
    if (code != 0) return code < 0 ? code : -1;
    OrbisUserServiceInitializeParams parameters = {};
    parameters.priority = ORBIS_KERNEL_PRIO_FIFO_LOWEST;
    code = sceUserServiceInitialize(&parameters);
    logCode("sceUserServiceInitialize", code);
    // An already initialized user service may return an error while still
    // allowing GetInitialUser, as in the canonical OpenOrbis controller sample.
    int user = -1;
    code = sceUserServiceGetInitialUser(&user);
    logCode("sceUserServiceGetInitialUser", code);
    if (code != 0) return code < 0 ? code : -1;
    int pad = scePadOpen(user, 0, 0, nullptr);
    logCode("scePadOpen", pad);
    return pad;
}
}

int main() {
    initializeLogs();
    applicationExit.initialize();
    logCode("system service module",applicationExit.moduleCode);
    services.initialize(logCode);
    Display display;
    int code = services.video==0?display.open():services.video;
    if (code != 0) {
        logCode("DISPLAY INITIALIZATION FAILED", code);
        // Leave the app alive so the last startup stage can be recovered.
        for (;;) sceKernelUsleep(100000);
    }
    // Start at one so an initial flipArg of zero cannot look like completion.
    draw(display.frames[display.current], 1, false);
    code = display.present(1);
    logCode("FIRST FRAME PRESENTED", code);
    if (code != 0) for (;;) sceKernelUsleep(100000);
    const int pad = services.user!=0?services.user:services.pad!=0?services.pad:openPad();
    bool wasConnected = false;
    uint32_t previous = 0;
    int previousRead = 0;
    for (int64_t frame = 2;; ++frame) {
        OrbisPadData input = {};
        int read = pad >= 0 ? scePadReadState(pad, &input) : pad;
        const bool connected = read >= 0 && input.connected;
        if (frame == 2 || connected != wasConnected || read != previousRead) {
            logCode("scePadReadState", read);
            logCode("pad connected", connected ? 1 : 0);
        }
        wasConnected = connected;
        previousRead = read;
        const uint32_t buttons = connected ? input.buttons : 0;
        uint32_t pressed = buttons & ~previous;
        previous = buttons;
#ifdef PS4JAVA_EMULATOR_SMOKE
        if(frame==120) pressed |= ORBIS_PAD_BUTTON_CIRCLE;
#endif
        if (pressed & ORBIS_PAD_BUTTON_CIRCLE) {
            writeLog("SHELL EXIT REQUESTED\n");
            logCode("shell exit returned",applicationExit.request());
            exitReturned=true;
        }
        draw(display.frames[display.current], frame, connected);
        code = display.present(frame);
        if (code != 0) {
            logCode("FLIP FAILED", code);
            // Keep the last test pattern visible; exit remains available via PS.
            for (;;) sceKernelUsleep(100000);
        }
    }
}
