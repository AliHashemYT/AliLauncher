// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/runtime.hpp"
#include <algorithm>
#include <fstream>
#include <stdexcept>
#include <vector>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif

namespace ps4java {
namespace {
fs::path project_root() {
#ifdef _WIN32
    std::vector<wchar_t> exe(32768);
    auto size = GetModuleFileNameW(nullptr, exe.data(), static_cast<DWORD>(exe.size()));
    if (size > 0 && size < exe.size()) {
        fs::path parent = fs::path(std::wstring(exe.data(), size)).parent_path();
        for (int n = 0; n < 4 && !parent.empty(); ++n, parent = parent.parent_path())
            if (fs::exists(parent / ".deps/jdk-17.0.16+8/bin/java.exe")) return parent;
    }
#endif
    return fs::current_path();
}

fs::path java_home() { return project_root() / ".deps/jdk-17.0.16+8"; }
Json read_probe(const fs::path& path) {
    try {
        if (fs::file_size(path) > 1024 * 1024) return Json{{"status", "invalid"}};
        std::ifstream stream(path);
        Json report; stream >> report; return report;
    } catch (...) { return Json{{"status", "not_run"}}; }
}
void redact(std::string& value, const std::vector<std::string>& secrets) {
    for (const auto& secret : secrets) {
        if (secret.empty()) continue;
        size_t found = 0;
        while ((found = value.find(secret, found)) != std::string::npos) {
            value.replace(found, secret.size(), "[REDACTED]"); found += 10;
        }
    }
}
#ifdef _WIN32
std::wstring utf16(const std::string& value) {
    if (value.empty()) return {};
    int size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, value.data(), static_cast<int>(value.size()), nullptr, 0);
    if (!size) throw std::runtime_error("Invalid UTF-8 in JVM arguments.");
    std::wstring out(static_cast<size_t>(size), L'\0');
    MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, value.data(), static_cast<int>(value.size()), out.data(), size);
    return out;
}
std::wstring quoted(const std::wstring& value) {
    std::wstring out = L"\"";
    size_t slashes = 0;
    for (wchar_t c : value) {
        if (c == L'\\') { ++slashes; continue; }
        if (c == L'\"') out.append(slashes * 2 + 1, L'\\');
        else out.append(slashes, L'\\');
        out.push_back(c); slashes = 0;
    }
    out.append(slashes * 2, L'\\'); out.push_back(L'\"'); return out;
}
class Handle {
public:
    HANDLE value = nullptr;
    ~Handle() { if (value && value != INVALID_HANDLE_VALUE) CloseHandle(value); }
};
std::vector<wchar_t> child_environment() {
    // JVM profiles own their flags: discard injected JVM-wide flags inherited from Windows.
    LPWCH env = GetEnvironmentStringsW();
    if (!env) throw std::runtime_error("Cannot read process environment.");
    std::vector<wchar_t> result;
    for (auto line = env; *line; line += wcslen(line) + 1) {
        std::wstring value(line);
        auto eq = value.find(L'=');
        auto name = value.substr(0, eq);
        if (_wcsicmp(name.c_str(), L"_JAVA_OPTIONS") == 0 || _wcsicmp(name.c_str(), L"JAVA_TOOL_OPTIONS") == 0 || _wcsicmp(name.c_str(), L"JDK_JAVA_OPTIONS") == 0) continue;
        result.insert(result.end(), value.begin(), value.end()); result.push_back(L'\0');
    }
    FreeEnvironmentStringsW(env); result.push_back(L'\0');
    return result;
}
struct ProcessResult { DWORD exit_code{}; std::string output; DWORD pid{}; };
ProcessResult run_java(const fs::path& home, const std::vector<std::string>& args,
                       const fs::path& workdir, const fs::path& log,
                       const std::vector<std::string>& secrets) {
    const fs::path java = home / "bin/java.exe";
    if (!fs::exists(java)) throw std::runtime_error("Portable Java 17 is missing. Run scripts/bootstrap-desktop.ps1.");
    std::wstring command = quoted(java.wstring());
    for (const auto& arg : args) command += L" " + quoted(utf16(arg));
    if (command.size() >= 32767) throw std::runtime_error("JVM argument list exceeds Windows process limits.");
    SECURITY_ATTRIBUTES security{sizeof(SECURITY_ATTRIBUTES), nullptr, TRUE};
    Handle reader, writer, input;
    if (!CreatePipe(&reader.value, &writer.value, &security, 0)) throw std::runtime_error("Cannot create JVM output pipe.");
    SetHandleInformation(reader.value, HANDLE_FLAG_INHERIT, 0);
    input.value = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &security, OPEN_EXISTING, 0, nullptr);
    if (input.value == INVALID_HANDLE_VALUE) throw std::runtime_error("Cannot create JVM standard input.");
    // Inherit only stdio, never the launcher's sockets or unrelated open profile files.
    STARTUPINFOEXW startup{}; startup.StartupInfo.cb = sizeof(startup);
    startup.StartupInfo.dwFlags = STARTF_USESTDHANDLES; startup.StartupInfo.hStdOutput = writer.value;
    startup.StartupInfo.hStdError = writer.value; startup.StartupInfo.hStdInput = input.value;
    SIZE_T attributes_size = 0;
    InitializeProcThreadAttributeList(nullptr, 1, 0, &attributes_size);
    std::vector<unsigned char> attributes(attributes_size);
    startup.lpAttributeList = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(attributes.data());
    if (!InitializeProcThreadAttributeList(startup.lpAttributeList, 1, 0, &attributes_size))
        throw std::runtime_error("Cannot initialize JVM handle inheritance.");
    HANDLE child_handles[]{writer.value, input.value};
    if (!UpdateProcThreadAttribute(startup.lpAttributeList, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
            child_handles, sizeof(child_handles), nullptr, nullptr)) {
        DeleteProcThreadAttributeList(startup.lpAttributeList);
        throw std::runtime_error("Cannot restrict JVM handle inheritance.");
    }
    PROCESS_INFORMATION process{};
    auto environment = child_environment();
    auto directory = workdir.wstring();
    const auto started = CreateProcessW(java.c_str(), command.data(), nullptr, nullptr, TRUE,
            CREATE_UNICODE_ENVIRONMENT | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT, environment.data(),
            directory.empty() ? nullptr : directory.c_str(), &startup.StartupInfo, &process);
    const auto start_error = GetLastError();
    DeleteProcThreadAttributeList(startup.lpAttributeList);
    if (!started) throw std::runtime_error("JVM process could not start (Windows error " + std::to_string(start_error) + ").");
    Handle process_handle, thread; process_handle.value = process.hProcess; thread.value = process.hThread;
    CloseHandle(writer.value); writer.value = nullptr;
    std::ofstream log_stream;
    if (!log.empty()) log_stream.open(log, std::ios::binary | std::ios::trunc);
    ProcessResult result; result.pid = process.dwProcessId;
    std::string pending;
    bool discarding_line = false;
    char buffer[4096]; DWORD count;
    auto emit = [&](std::string line) {
        redact(line, secrets);
        if (log_stream) log_stream << line;
        // Retain bounded diagnostic output; never return Minecraft output in launch reports.
        if (result.output.size() < 65536) result.output.append(line.substr(0, 65536 - result.output.size()));
    };
    while (ReadFile(reader.value, buffer, sizeof(buffer), &count, nullptr) && count) {
        std::string chunk(buffer, count);
        if (discarding_line) {
            const auto end = chunk.find('\n');
            if (end == std::string::npos) continue;
            chunk.erase(0, end + 1); discarding_line = false;
        }
        pending.append(chunk);
        size_t newline;
        while ((newline = pending.find('\n')) != std::string::npos) {
            emit(pending.substr(0, newline + 1)); pending.erase(0, newline + 1);
        }
        // Do not emit partial lines, because a secret could straddle chunks. Discard abusive lines.
        if (pending.size() > 1024 * 1024) {
            emit("[Oversized JVM output line omitted]\n"); pending.clear(); discarding_line = true;
        }
    }
    if (!pending.empty()) emit(pending);
    WaitForSingleObject(process_handle.value, INFINITE);
    if (!GetExitCodeProcess(process_handle.value, &result.exit_code)) throw std::runtime_error("Cannot read JVM exit code.");
    return result;
}
#endif
}

Json runtime_capabilities() {
    Json report{{"target", "ps4"}, {"firmware", "11.00"}, {"native_play_enabled", false},
                {"ps4_verified", false}, {"console_tested", false},
                {"blockers", Json::array({"PS4 Java 17 port is not built.", "PS4 OpenGL 3.2 and LWJGL native ports are not built.", "No console gameplay evidence is available."})}};
#ifdef _WIN32
    report["platform"] = "windows-x64";
    report["desktop_java"] = {{"available", false}, {"required_major", 17}, {"home", java_home().string()}};
    try {
        const auto check = run_java(java_home(), {"-version"}, project_root(), {}, {});
        const bool java17 = check.exit_code == 0 && check.output.find("version \"17.") != std::string::npos;
        report["desktop_java"]["available"] = java17;
        report["desktop_java"]["version_output"] = check.output;
        report["desktop_java"]["embedded_jvm_library_present"] = fs::exists(java_home() / "bin/server/jvm.dll");
    } catch (const std::exception& error) { report["desktop_java"]["error"] = error.what(); }
#else
    report["platform"] = "unsupported-desktop";
    report["desktop_java"] = {{"available", false}, {"required_major", 17}};
#endif
    report["desktop_java_probe"] = read_probe(project_root() / "artifacts/desktop-java-report.json");
    report["desktop_embedded_java_probe"] = read_probe(project_root() / "artifacts/desktop-embedded-java-report.json");
    report["desktop_graphics_probe"] = read_probe(project_root() / "artifacts/desktop-gl-report.json");
    report["native_diagnostic_build"] = read_probe(project_root() / "build/ps4/build-evidence.json");
    report["desktop_test_enabled"] = report["desktop_java"].value("available", false);
    return report;
}

Json launch_desktop(const Json& details) {
#ifdef _WIN32
    if (!details.value("desktop_natives_installed", false)) throw std::runtime_error("Install the desktop native test libraries before launching.");
    if (details.value("java_major", 0) != 17) throw std::runtime_error("This runtime supports the pinned Minecraft Java 17 profile only.");
    const fs::path directory = details.at("game_directory").get<std::string>();
    if (!directory.is_absolute() || !fs::is_directory(directory)) throw std::runtime_error("Game directory must be an existing absolute profile directory.");
    std::vector<std::string> args;
    if (details.contains("arguments")) args = details.at("arguments").get<std::vector<std::string>>();
    else {
        args = details.at("jvm_args").get<std::vector<std::string>>();
        const auto jars = details.at("classpath").get<std::vector<std::string>>();
        std::string classpath;
        for (const auto& jar : jars) { if (!classpath.empty()) classpath += ';'; classpath += jar; }
        args.insert(args.end(), {"-cp", classpath, details.at("main_class").get<std::string>()});
        const auto game_args = details.at("game_args").get<std::vector<std::string>>();
        args.insert(args.end(), game_args.begin(), game_args.end());
    }
    if (args.empty()) throw std::runtime_error("No JVM arguments were supplied.");
    auto secrets = details.value("sensitive_values", std::vector<std::string>{});
    for (size_t n = 0; n + 1 < args.size(); ++n) if (args[n] == "--accessToken") secrets.push_back(args[n + 1]);
    fs::create_directories(directory / "logs");
    const auto log = directory / "logs/desktop-launcher.log";
    const auto result = run_java(java_home(), args, directory, log, secrets);
    return Json{{"started", true}, {"finished", true}, {"platform", "windows-x64"},
                {"exit_code", result.exit_code}, {"process_id", result.pid}, {"log_path", log.string()},
                {"native_ps4", false}};
#else
    (void)details;
    throw std::runtime_error("Desktop execution is currently implemented for Windows x64 only.");
#endif
}
}
