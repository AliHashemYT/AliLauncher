#include "ps4java/runtime.hpp"
#include <fstream>
#include <iostream>
#include <stdexcept>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

using namespace ps4java;
namespace {
void require(bool value,const char* message) { if(!value)throw std::runtime_error(message); }
void rejects(const Json& details) {
    bool rejected=false;
    try { launch_desktop(details); }catch(const std::exception&){ rejected=true; }
    require(rejected,"Invalid desktop launch request was accepted.");
}
}

int main() {
    fs::path directory=fs::absolute("runtime-test-"+random_hex(8));
    try {
        const auto capabilities=runtime_capabilities();
        require(!capabilities.at("native_play_enabled").get<bool>(),"PC reference incorrectly enabled native PS4 Play.");
        require(!capabilities.at("ps4_verified").get<bool>(),"PC reference incorrectly claims PS4 verification.");
        require(capabilities.at("desktop_java").at("available").get<bool>(),"Pinned Java 17 not available.");
        fs::create_directories(directory);
        const auto source=directory/"ArgumentProbe.java";
        std::ofstream java(source);
        java<<"public class ArgumentProbe { public static void main(String[] args) { "
              "if (!args[0].equals(\"quoted \\\"text\\\" path\\\\ends\\\\\")) throw new AssertionError(\"quote\"); "
              "if (!args[1].equals(\"caf\\u00e9\")) throw new AssertionError(\"unicode\"); "
              "System.out.println(\"x\".repeat(4090)+args[2]); "
              "System.err.println(\"token=\"+args[2]); System.out.println(\"roundtrip-ok\"); }}";
        java.close();
        Json details{{"game_directory",directory.string()},{"java_major",17},{"desktop_natives_installed",true},
            {"arguments",Json::array({"-Xmx256m",source.string(),"quoted \"text\" path\\ends\\",u8"café","SECRET_RUNTIME_TOKEN_12345"})},
            {"sensitive_values",Json::array({"SECRET_RUNTIME_TOKEN_12345"})}};
#ifdef _WIN32
        // This flag would make Java fail if inherited. Runtime strips injected JVM-wide flags.
        SetEnvironmentVariableW(L"_JAVA_OPTIONS",L"-XX:DeliberatelyInvalidOptionForRuntimeTest");
#endif
        const auto result=launch_desktop(details);
#ifdef _WIN32
        SetEnvironmentVariableW(L"_JAVA_OPTIONS",nullptr);
#endif
        require(result.at("exit_code").get<int>()==0,"Java argument roundtrip failed.");
        const auto log=read_file(result.at("log_path").get<std::string>());
        require(log.find("SECRET_RUNTIME_TOKEN_12345")==std::string::npos,"A token leaked into captured JVM output.");
        require(log.find("[REDACTED]")!=std::string::npos,"Redacted output marker missing.");
        require(log.find("roundtrip-ok")!=std::string::npos,"Probe did not finish.");
        auto invalid=details;invalid["desktop_natives_installed"]=false;rejects(invalid);
        invalid=details;invalid["java_major"]=21;rejects(invalid);
        invalid=details;invalid["game_directory"]="relative-profile";rejects(invalid);
        details["arguments"]=Json::array({"-XX:DeliberatelyInvalidOptionForExitTest"});
        require(launch_desktop(details).at("exit_code").get<int>()!=0,"Failed JVM exit code was hidden.");
        fs::remove(directory/"logs/desktop-launcher.log");
        fs::remove(directory/"logs");
        fs::remove(source);
        fs::remove(directory);
        std::cout<<"Runtime subprocess, argument encoding, redaction, environment, and gating passed.\n";
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<"\n";
        // Preserve failure logs/source for debugging.
        return 1;
    }
}
