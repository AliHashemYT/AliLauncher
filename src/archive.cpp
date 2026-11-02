// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/archive.hpp"
#include <miniz.h>
#include <stdexcept>
#include <set>
#include <cctype>
#include <algorithm>
namespace ps4java {
std::map<std::string,std::string> read_zip_entries(const fs::path& path,size_t max_total,size_t max_file) {
    mz_zip_archive zip{};
    if(!mz_zip_reader_init_file(&zip,path.string().c_str(),0)) throw std::runtime_error("Cannot read ZIP archive");
    struct Guard {mz_zip_archive* zip; ~Guard(){mz_zip_reader_end(zip);}} guard{&zip};
    const auto count=mz_zip_reader_get_num_files(&zip);
    if(count>10000) throw std::runtime_error("Archive has too many entries");
    std::map<std::string,std::string> result; std::set<std::string> names; size_t total=0;
    for(mz_uint i=0;i<count;++i) {
        mz_zip_archive_file_stat stat{}; if(!mz_zip_reader_file_stat(&zip,i,&stat)) throw std::runtime_error("Invalid ZIP entry");
        std::string name=stat.m_filename;
        const bool dir=mz_zip_reader_is_file_a_directory(&zip,i)!=0;
        if(dir&&!name.empty()&&name.back()=='/') name.pop_back();
        if(!safe_relative_path(name)) throw std::runtime_error("Unsafe ZIP entry path");
        const unsigned mode=stat.m_external_attr>>16;
        if((mode&0170000)==0120000) throw std::runtime_error("ZIP symbolic links are forbidden");
        std::string folded=name; std::transform(folded.begin(),folded.end(),folded.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});
        if(!names.insert(folded).second) throw std::runtime_error("Duplicate ZIP entry");
        if(stat.m_is_encrypted || stat.m_uncomp_size>max_file || stat.m_uncomp_size>max_total-total) throw std::runtime_error("Encrypted or oversized ZIP entry");
        if(dir) continue;
        total+=static_cast<size_t>(stat.m_uncomp_size);
        std::string bytes(static_cast<size_t>(stat.m_uncomp_size),'\0');
        if(!mz_zip_reader_extract_to_mem(&zip,i,bytes.data(),bytes.size(),0)) throw std::runtime_error("ZIP entry CRC/decompression failed");
        result.emplace(name,std::move(bytes));
    }
    return result;
}
void extract_zip_safely(const fs::path& archive,const fs::path& dest,size_t max_total,size_t max_file) {
    const auto entries=read_zip_entries(archive,max_total,max_file);
    fs::create_directories(dest);
    for(const auto& item:entries) atomic_write(confined_path(dest,item.first),item.second);
}
}
