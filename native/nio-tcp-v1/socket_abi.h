#ifndef PS4JAVA_TCP_SOCKET_ABI_H
#define PS4JAVA_TCP_SOCKET_ABI_H
#include <stddef.h>
#include <sys/socket.h>
#include <netinet/in.h>
_Static_assert(sizeof(sa_family_t)==1 && sizeof(socklen_t)==4,"BSD address widths");
_Static_assert(sizeof(struct sockaddr)==16,"BSD generic address size");
_Static_assert(sizeof(struct sockaddr_in)==16,"BSD IPv4 address size");
_Static_assert(offsetof(struct sockaddr_in,sin_len)==0 && offsetof(struct sockaddr_in,sin_family)==1,"IPv4 length/family");
_Static_assert(offsetof(struct sockaddr_in,sin_port)==2 && offsetof(struct sockaddr_in,sin_addr)==4,"IPv4 port/address");
_Static_assert(sizeof(struct sockaddr_in6)==28,"BSD IPv6 address size");
_Static_assert(offsetof(struct sockaddr_in6,sin6_addr)==8 && offsetof(struct sockaddr_in6,sin6_scope_id)==24,"IPv6 address/scope");
_Static_assert(AF_INET==2 && AF_INET6==28,"SDK address families");
#endif
