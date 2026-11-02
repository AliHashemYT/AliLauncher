// AliLauncher — created and maintained by AliHashemYT.
#pragma once

#include "ps4java/platform.hpp"
#include <chrono>
#include <filesystem>
#include <functional>
#include <set>
#include <string>

namespace ps4java {

// Serialized service operations. The caller must not persist launch_details(),
// which contains a short-lived access token needed by the game.
class LauncherServices {
public:
    LauncherServices(HttpClient& http, std::filesystem::path root,
                     std::string microsoftClientId = {});
    Json dispatch(const std::string& action, const Json& params = Json::object());
    Json status() const;
    Json launch_details(const std::string& profileId);
    void set_profile_running(const std::string& id, bool running);
    void set_progress_callback(std::function<void(const Json&)> callback);
    std::filesystem::path profile_directory(const std::string& id) const;
    std::filesystem::path profile_game_directory(const std::string& id) const;

private:
    HttpClient& http_;
    std::filesystem::path root_;
    std::string client_id_;
    std::function<void(const Json&)> progress_callback_;
    std::set<std::string> running_;
    Json account_ = Json::object();
    std::string minecraft_token_, refresh_token_, device_code_;
    std::chrono::steady_clock::time_point token_expiry_{}, device_expiry_{}, next_poll_{};
    int poll_interval_ = 5;
    Json progress_ = {{"phase", "idle"}, {"current", 0}, {"total", 0}};

    Json get_json(const std::string& url);
    Json post_json(const std::string& url, const Json& body,
                   const std::map<std::string,std::string>& headers = {});
    Json authenticated_get(const std::string& url);
    Json read_profile(const std::string& id) const;
    void save_profile(const Json& profile);
    void require_unlocked(const std::string& id) const;
    void progress(const std::string& phase, std::size_t current, std::size_t total,
                  const std::string& message = {});
    std::filesystem::path download(const std::string& url, const std::string& hash,
                                   const std::string& algorithm, std::int64_t size = -1);
    Json install_minecraft(const std::string& id, bool desktopNatives, bool assets);
    Json install_fabric(const std::string& id, const std::string& version);
    Json install_modrinth(const std::string& id, const std::string& versionId);
    Json import_modpack(const std::string& id, const std::filesystem::path& archive);
    Json finish_auth(const std::string& microsoftAccessToken);
    Json begin_auth(const Json& params);
    Json poll_auth();
    Json refresh_auth();
};

// Shared validation for LAN/file-management callers. No absolute paths, device
// paths, symlinks, ADS, parent traversal or Windows-reserved names are accepted.
std::filesystem::path safe_profile_path(const std::filesystem::path& base,
                                        const std::string& relative);
void run_services_tests();

} // namespace ps4java
