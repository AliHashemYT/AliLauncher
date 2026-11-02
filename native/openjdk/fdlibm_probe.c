#include "fdlibm_probe.h"
#include <stdint.h>
#include <errno.h>
extern double jsin(double), jcos(double), jsqrt(double), jlog(double), jexp(double);
static int near(double a, double b) { double d=a-b; return d<1e-12 && d>-1e-12; }
int ps4j_fdlibm_probe(void) {
    if(jsqrt(4.0)!=2.0 || jsqrt(16.0)!=4.0 || jlog(1.0)!=0.0 || jexp(0.0)!=1.0) return EIO;
    if(!near(jsin(0.5),0.479425538604203) || !near(jcos(0.5),0.8775825618903728)) return EIO;
    double nan=jsqrt(-1.0); if(nan==nan) return EIO;
    union { double number; uint64_t bits; } negative_zero;
    negative_zero.bits=0x8000000000000000ULL;
    union { double number; uint64_t bits; } result;
    result.number=jsqrt(negative_zero.number);
    return result.bits==negative_zero.bits?0:EIO;
}
