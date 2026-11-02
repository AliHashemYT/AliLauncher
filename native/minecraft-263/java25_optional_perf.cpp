// AliLauncher by AliHashemYT: unsupported system-wide counters stay errors.
// This is not a zero-load/zero-process implementation and never reports success.
#include "runtime/os.hpp"
#include "runtime/os_perf.hpp"
CPUInformationInterface::CPUInformationInterface():_cpu_info(nullptr){}
CPUInformationInterface::~CPUInformationInterface(){}
bool CPUInformationInterface::initialize(){return false;}
int CPUInformationInterface::cpu_information(CPUInformation&){return OS_ERR;}
CPUPerformanceInterface::CPUPerformanceInterface():_impl(nullptr){}
CPUPerformanceInterface::~CPUPerformanceInterface(){}
bool CPUPerformanceInterface::initialize(){return false;}
int CPUPerformanceInterface::cpu_load(int,double*)const{return OS_ERR;}
int CPUPerformanceInterface::context_switch_rate(double*)const{return OS_ERR;}
int CPUPerformanceInterface::cpu_load_total_process(double*)const{return OS_ERR;}
int CPUPerformanceInterface::cpu_loads_process(double*,double*,double*)const{return OS_ERR;}
SystemProcessInterface::SystemProcessInterface():_impl(nullptr){}
SystemProcessInterface::~SystemProcessInterface(){}
bool SystemProcessInterface::initialize(){return false;}
int SystemProcessInterface::system_processes(SystemProcess** p,int* n)const{if(p)*p=nullptr;if(n)*n=0;return OS_ERR;}
NetworkPerformanceInterface::NetworkPerformanceInterface():_impl(nullptr){}
NetworkPerformanceInterface::~NetworkPerformanceInterface(){}
bool NetworkPerformanceInterface::initialize(){return false;}
int NetworkPerformanceInterface::network_utilization(NetworkInterface** p)const{if(p)*p=nullptr;return OS_ERR;}
