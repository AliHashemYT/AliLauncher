#include "ffi_probe.h"
#include <ffi.h>
#include <errno.h>
#include <stdint.h>
#include <stdarg.h>
#include <string.h>

#define KEEP_CALL __attribute__((noinline))
typedef struct Mixed { int64_t integer; double decimal; } Mixed;
typedef struct Large { uint64_t a, b, c; } Large;
static KEEP_CALL int8_t signed_byte(int8_t a, int16_t b) { return (int8_t)(a + b); }
static KEEP_CALL double mixed_scalar(int32_t a, float b, double c, uint64_t d) {
    return (double)a + (double)b * 2.0 + c * 4.0 + (double)d;
}
static KEEP_CALL void *pointer_identity(void *a, uint64_t b) { return (char *)a + b; }
static KEEP_CALL uint64_t integer_spill(uint64_t a, uint64_t b, uint64_t c,
    uint64_t d, uint64_t e, uint64_t f, uint64_t g, uint64_t h, uint64_t i, double j) {
    return a + 2*b + 3*c + 4*d + 5*e + 6*f + 7*g + 8*h + 9*i + (uint64_t)j;
}
static KEEP_CALL double float_spill(double a, double b, double c, double d, double e,
    double f, double g, double h, double i, double j) {
    return a + 2*b + 3*c + 4*d + 5*e + 6*f + 7*g + 8*h + 9*i + 10*j;
}
static KEEP_CALL Mixed small_structure(Mixed a, int64_t b, double c) {
    Mixed out = {a.integer + b, a.decimal + c}; return out;
}
static KEEP_CALL Large large_structure(Large a, uint64_t b) {
    Large out = {a.a + b, a.b * 2, a.c + a.a}; return out;
}
static KEEP_CALL double variadic_sum(int32_t count, double base, ...) {
    va_list args; va_start(args, base);
    for (int32_t i = 0; i < count; ++i) base += va_arg(args, double);
    va_end(args); return base;
}
static KEEP_CALL long double extended_float(long double a, long double b) { return a * 2 + b; }

static int call(ffi_type *result_type, unsigned count, ffi_type **types, void **values,
                void (*function)(void), void *result) {
    ffi_cif cif;
    ffi_status status = ffi_prep_cif(&cif, FFI_UNIX64, count, result_type, types);
    if (status != FFI_OK) return 100 + (int)status;
    ffi_call(&cif, function, result, values); return 0;
}
static int scalar_sign(void) {
    int8_t a = -64; int16_t b = 9; ffi_sarg out = 0;
    ffi_type *types[] = {&ffi_type_sint8, &ffi_type_sint16}; void *values[] = {&a, &b};
    int code = call(&ffi_type_sint8, 2, types, values, FFI_FN(signed_byte), &out);
    return code ? code : (out == -55 ? 0 : 201);
}
static int scalar_mix(void) {
    int32_t a = -30; float b = 1.25f; double c = 7.125; uint64_t d = 123; double out = 0;
    ffi_type *types[] = {&ffi_type_sint32, &ffi_type_float, &ffi_type_double, &ffi_type_uint64};
    void *values[] = {&a, &b, &c, &d};
    int code = call(&ffi_type_double, 4, types, values, FFI_FN(mixed_scalar), &out);
    return code ? code : (out == 124.0 ? 0 : 202);
}
static int pointer_call(void) {
    char data[32]; void *a = data; uint64_t b = 17; void *out = 0;
    ffi_type *types[] = {&ffi_type_pointer, &ffi_type_uint64}; void *values[] = {&a, &b};
    int code = call(&ffi_type_pointer, 2, types, values, FFI_FN(pointer_identity), &out);
    return code ? code : (out == data + 17 ? 0 : 203);
}
static int integer_stack(void) {
    uint64_t inputs[9] = {1,2,3,4,5,6,7,8,9}, out = 0; double final = 0.0;
    ffi_type *types[10]; void *values[10];
    for(unsigned i=0;i<9;++i) {types[i]=&ffi_type_uint64; values[i]=&inputs[i];}
    types[9]=&ffi_type_double; values[9]=&final;
    int code = call(&ffi_type_uint64, 10, types, values, FFI_FN(integer_spill), &out);
    return code ? code : (out == 285 ? 0 : 204);
}
static int floating_stack(void) {
    double inputs[10] = {1,2,3,4,5,6,7,8,9,10}, out = 0; ffi_type *types[10]; void *values[10];
    for(unsigned i=0;i<10;++i) {types[i]=&ffi_type_double; values[i]=&inputs[i];}
    int code = call(&ffi_type_double, 10, types, values, FFI_FN(float_spill), &out);
    return code ? code : (out == 385.0 ? 0 : 205);
}
static int mixed_structure(void) {
    ffi_type *elements[] = {&ffi_type_sint64, &ffi_type_double, 0};
    ffi_type structure = {0, 0, FFI_TYPE_STRUCT, elements};
    Mixed input = {-17, 1.25}, out = {0,0}; int64_t b = 21; double c = 3.5;
    ffi_type *types[] = {&structure, &ffi_type_sint64, &ffi_type_double}; void *values[] = {&input,&b,&c};
    int code = call(&structure, 3, types, values, FFI_FN(small_structure), &out);
    return code ? code : (structure.size==sizeof(Mixed) && structure.alignment==_Alignof(Mixed) &&
        out.integer==4 && out.decimal==4.75 ? 0 : 206);
}
static int memory_structure(void) {
    ffi_type *elements[] = {&ffi_type_uint64, &ffi_type_uint64, &ffi_type_uint64, 0};
    ffi_type structure = {0, 0, FFI_TYPE_STRUCT, elements}; Large input = {7,13,29}, out = {0,0,0}; uint64_t b=11;
    ffi_type *types[] = {&structure,&ffi_type_uint64}; void *values[] = {&input,&b};
    int code = call(&structure, 2, types, values, FFI_FN(large_structure), &out);
    return code ? code : (structure.size==sizeof(Large) && structure.alignment==_Alignof(Large) &&
        out.a==18 && out.b==26 && out.c==36 ? 0 : 207);
}
static int variadic_call(void) {
    int32_t count=3; double args[4]={0.5,1.0,2.5,4.0},out=0; ffi_cif cif;
    ffi_type *types[]={&ffi_type_sint32,&ffi_type_double,&ffi_type_double,&ffi_type_double,&ffi_type_double};
    void *values[]={&count,&args[0],&args[1],&args[2],&args[3]};
    ffi_status status = ffi_prep_cif_var(&cif,FFI_UNIX64,2,5,&ffi_type_double,types);
    if(status!=FFI_OK) return 100+(int)status;
    ffi_call(&cif,FFI_FN(variadic_sum),&out,values); return out==8.0 ? 0 : 208;
}
static int extended_call(void) {
    long double a=1.125L,b=-0.25L,out=0; ffi_type *types[]={&ffi_type_longdouble,&ffi_type_longdouble};
    void *values[]={&a,&b}; int code=call(&ffi_type_longdouble,2,types,values,FFI_FN(extended_float),&out);
    return code ? code : (out==2.0L ? 0 : 209);
}
const char *ps4j_ffi_probe_case_name(unsigned int index) {
    static const char *names[PS4J_FFI_PROBE_CASES] = {"signed-byte-return", "mixed-scalar", "pointer",
        "integer-stack-spill", "float-stack-spill", "mixed-structure", "large-structure", "variadic", "long-double"};
    return index<PS4J_FFI_PROBE_CASES ? names[index] : "invalid";
}
const char *ps4j_ffi_version(void) { return "3.4.8"; }
int ps4j_ffi_probe(Ps4jFfiProbeReport *report) {
    if(!report) return EINVAL;
    memset(report,0,sizeof(*report)); report->schema=1; report->case_count=PS4J_FFI_PROBE_CASES;
    report->closure_code=ENOSYS;
    int (*cases[PS4J_FFI_PROBE_CASES])(void)={scalar_sign,scalar_mix,pointer_call,integer_stack,
        floating_stack,mixed_structure,memory_structure,variadic_call,extended_call};
    int first=0;
    for(unsigned i=0;i<PS4J_FFI_PROBE_CASES;++i) {
        int code=cases[i](); report->case_codes[i]=code;
        if(code) {++report->failed; if(!first)first=code;} else ++report->passed;
    }
    return first;
}
