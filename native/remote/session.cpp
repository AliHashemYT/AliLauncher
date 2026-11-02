// SPDX-License-Identifier: AGPL-3.0-only
// Local PS4 session adapter. Upstream protocol code remains in pinned Chiaki-NG.
#include <winsock2.h>
#include <windows.h>
#include <wincrypt.h>
#include <chiaki/session.h>
#include <nlohmann/json.hpp>
#include <atomic>
#include <condition_variable>
#include <fstream>
#include <iostream>
#include <mutex>
#include <thread>
#include <map>
using json=nlohmann::json;
static constexpr const char* host="192.168.1.15";
struct Credentials { unsigned char account[8], regist[16], morning[16]; };
static std::mutex mutex;
static std::condition_variable condition;
static bool registration_done=false, registration_ok=false;
static Credentials credentials{};
static std::atomic<bool> connected{false}, quit{false};
static void registration(ChiakiRegistEvent* event, void*) {
    std::lock_guard<std::mutex> lock(mutex);
    registration_ok=event->type==CHIAKI_REGIST_EVENT_TYPE_FINISHED_SUCCESS && event->registered_host;
    if(registration_ok) {
        memcpy(credentials.regist,event->registered_host->rp_regist_key,16);
        memcpy(credentials.morning,event->registered_host->rp_key,16);
    }
    registration_done=true; condition.notify_all();
}
static void events(ChiakiEvent* event, void*) {
    if(event->type==CHIAKI_EVENT_CONNECTED) connected=true;
    if(event->type==CHIAKI_EVENT_QUIT) { connected=false; quit=true; }
    condition.notify_all();
}
static bool video(uint8_t*,size_t,int32_t,bool,void*) { return true; }
static void protect(const char* path) {
    DATA_BLOB input{sizeof(credentials),reinterpret_cast<BYTE*>(&credentials)},output{};
    if(!CryptProtectData(&input,L"PS4 local pairing",nullptr,nullptr,nullptr,CRYPTPROTECT_UI_FORBIDDEN,&output))
        throw std::runtime_error("credential_protection_failed");
    std::ofstream file(path,std::ios::binary|std::ios::trunc);
    file.write(reinterpret_cast<char*>(output.pbData),output.cbData);
    SecureZeroMemory(output.pbData,output.cbData); LocalFree(output.pbData);
    if(!file) throw std::runtime_error("credential_write_failed");
}
static void load(const char* path) {
    std::ifstream file(path,std::ios::binary);
    std::string blob((std::istreambuf_iterator<char>(file)),{});
    if(blob.empty() || blob.size()>4096) throw std::runtime_error("pairing_required");
    DATA_BLOB input{static_cast<DWORD>(blob.size()),reinterpret_cast<BYTE*>(blob.data())},output{};
    if(!CryptUnprotectData(&input,nullptr,nullptr,nullptr,nullptr,CRYPTPROTECT_UI_FORBIDDEN,&output))
        throw std::runtime_error("credential_load_failed");
    bool valid=output.cbData==sizeof(credentials);
    if(valid) memcpy(&credentials,output.pbData,sizeof(credentials));
    SecureZeroMemory(output.pbData,output.cbData); LocalFree(output.pbData);
    if(!valid) throw std::runtime_error("credential_size_invalid");
}
static void reply(json value) { std::cout<<value.dump()<<std::endl; }
int main(int argc,char** argv) {
    if(argc!=3) { reply({{"status","failed"},{"error","usage: pair|session protected-file"}}); return 2; }
    ChiakiLog log; chiaki_log_init(&log,0,nullptr,nullptr);
    if(chiaki_lib_init()!=CHIAKI_ERR_SUCCESS) return 2;
    try {
        if(std::string(argv[1])=="pair") {
            std::string line; std::getline(std::cin,line); auto request=json::parse(line);
            auto account=request.at("account").get<std::vector<unsigned char>>();
            std::string pin=request.at("pin");
            if(account.size()!=8 || pin.size()!=8 || pin.find_first_not_of("0123456789")!=std::string::npos)
                throw std::runtime_error("invalid_pairing_input");
            memcpy(credentials.account,account.data(),8);
            ChiakiRegistInfo info{}; info.target=CHIAKI_TARGET_PS4_10; info.host=host;
            memcpy(info.psn_account_id,credentials.account,8); info.pin=std::stoul(pin);
            ChiakiRegist regist{};
            auto code=chiaki_regist_start(&regist,&log,&info,registration,nullptr);
            if(code!=CHIAKI_ERR_SUCCESS) throw std::runtime_error("registration_start_failed");
            { std::unique_lock<std::mutex> lock(mutex);
              condition.wait_for(lock,std::chrono::seconds(20),[]{return registration_done;}); }
            chiaki_regist_stop(&regist); chiaki_regist_fini(&regist);
            if(!registration_done || !registration_ok) throw std::runtime_error("registration_failed_or_timed_out");
            protect(argv[2]); SecureZeroMemory(&credentials,sizeof(credentials));
            reply({{"status","paired"},{"host",host}}); return 0;
        }
        if(std::string(argv[1])!="session") throw std::runtime_error("unknown_mode");
        load(argv[2]); ChiakiConnectInfo info{}; info.host=host;
        memcpy(info.regist_key,credentials.regist,16); memcpy(info.morning,credentials.morning,16);
        memcpy(info.psn_account_id,credentials.account,8); info.packet_loss_max=0.05;
        chiaki_connect_video_profile_preset(&info.video_profile,CHIAKI_VIDEO_RESOLUTION_PRESET_720p,CHIAKI_VIDEO_FPS_PRESET_30);
        ChiakiSession session{};
        if(chiaki_session_init(&session,&info,&log)!=CHIAKI_ERR_SUCCESS) throw std::runtime_error("session_init_failed");
        chiaki_session_set_event_cb(&session,events,nullptr);
        chiaki_session_set_video_sample_cb(&session,video,nullptr);
        auto start=chiaki_session_start(&session);
        if(start!=CHIAKI_ERR_SUCCESS) { chiaki_session_fini(&session); throw std::runtime_error("session_start_failed"); }
        { std::unique_lock<std::mutex> lock(mutex);
          condition.wait_for(lock,std::chrono::seconds(20),[]{return connected.load()||quit.load();}); }
        ChiakiControllerState state; chiaki_controller_state_set_idle(&state);
        auto release=[&](){ chiaki_controller_state_set_idle(&state); return chiaki_session_set_controller_state(&session,&state); };
        if(connected) reply({{"status","connected"},{"host",host}});
        else reply({{"status","failed"},{"error","session_disconnected_or_timeout"}});
        const std::map<std::string,uint32_t> buttons={{"cross",CHIAKI_CONTROLLER_BUTTON_CROSS},{"circle",CHIAKI_CONTROLLER_BUTTON_MOON},
          {"square",CHIAKI_CONTROLLER_BUTTON_BOX},{"triangle",CHIAKI_CONTROLLER_BUTTON_PYRAMID},{"up",CHIAKI_CONTROLLER_BUTTON_DPAD_UP},
          {"down",CHIAKI_CONTROLLER_BUTTON_DPAD_DOWN},{"left",CHIAKI_CONTROLLER_BUTTON_DPAD_LEFT},{"right",CHIAKI_CONTROLLER_BUTTON_DPAD_RIGHT},
          {"options",CHIAKI_CONTROLLER_BUTTON_OPTIONS},{"ps",CHIAKI_CONTROLLER_BUTTON_PS}};
        std::string line;
        while(connected && std::getline(std::cin,line)) {
            if(!connected) break;
            try {
                auto request=json::parse(line); std::string command=request.at("command");
                if(command=="disconnect") break;
                if(command=="release") { auto code=release(); reply({{"status",code==CHIAKI_ERR_SUCCESS?"released":"failed"}}); continue; }
                if(command!="press") throw std::runtime_error("unknown_command");
                int duration=request.value("durationMs",120);
                if(duration<30 || duration>500) throw std::runtime_error("duration_out_of_bounds");
                auto button=buttons.find(request.at("button").get<std::string>());
                if(button==buttons.end()) throw std::runtime_error("unknown_button");
                release(); state.buttons=button->second;
                auto code=chiaki_session_set_controller_state(&session,&state);
                std::this_thread::sleep_for(std::chrono::milliseconds(duration)); auto released=release();
                reply({{"status",connected && code==CHIAKI_ERR_SUCCESS && released==CHIAKI_ERR_SUCCESS?"pressed_and_released":"failed"}});
            } catch(...) { release(); reply({{"status","failed"},{"error","invalid_command"}}); }
        }
        release(); chiaki_session_stop(&session); chiaki_session_join(&session); chiaki_session_fini(&session);
        SecureZeroMemory(&credentials,sizeof(credentials)); reply({{"status","disconnected"}}); return 0;
    } catch(const std::exception&) {
        // Parser exceptions may contain input fragments: never forward them.
        SecureZeroMemory(&credentials,sizeof(credentials)); reply({{"status","failed"},{"error","invalid_input_or_setup_failed"}}); return 1;
    }
}
