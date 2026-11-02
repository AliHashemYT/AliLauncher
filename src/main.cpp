// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/server.hpp"
#include "ps4java/runtime.hpp"
#include <iostream>
#include <cstdlib>
int main(int argc,char** argv) {
    try {
        ps4java::fs::path data="launcher-data";unsigned short port=8765;bool browser=true;std::string client;
        if(const char* value=std::getenv("PS4JAVA_CLIENT_ID"))client=value;
        for(int i=1;i<argc;++i) {
            std::string arg=argv[i];
            if(arg=="--data"&&i+1<argc)data=argv[++i];
            else if(arg=="--client-id"&&i+1<argc)client=argv[++i];
            else if(arg=="--port"&&i+1<argc){int number=std::stoi(argv[++i]);if(number<1024||number>65534)throw std::runtime_error("Port must be 1024..65534");port=static_cast<unsigned short>(number);}
            else if(arg=="--no-browser")browser=false;
            else if(arg=="--runtime-probe"){std::cout<<ps4java::runtime_capabilities().dump(2)<<"\n";return 0;}
            else if(arg=="--help"){std::cout<<"PS4 Java Launcher desktop harness\n--data DIR --port 8765 --client-id YOUR_MICROSOFT_CLIENT_ID --no-browser --runtime-probe\n";return 0;}
            else if(arg!="--serve")throw std::runtime_error("Unknown command-line option");
        }
        return ps4java::serve_launcher(ps4java::fs::absolute(data),port,client,browser);
    } catch(const std::exception& e){std::cerr<<"Launcher: "<<e.what()<<"\n";return 1;}
}
