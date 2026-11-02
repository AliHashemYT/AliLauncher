"""Four bit conversions are pure Zero-stack reinterpretations, not a JIT."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SRC=ROOT/'.deps/openjdk17-bsd/src/hotspot'
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 out=HERE/'zero-fastbits';assert not out.exists();out.mkdir()
 entries=['java_lang_Float_intBitsToFloat','java_lang_Float_floatToRawIntBits','java_lang_Double_longBitsToDouble','java_lang_Double_doubleToRawLongBits']
 files=['share/interpreter/abstractInterpreter.cpp','share/interpreter/zero/zeroInterpreterGenerator.cpp','cpu/zero/zeroInterpreter_zero.cpp','cpu/zero/zeroInterpreter_zero.hpp']
 for name in files:
  t=(SRC/name).read_text(encoding='utf-8')
  if name.endswith('/abstractInterpreter.cpp'):
   a=t.index('      case vmIntrinsics::_intBitsToFloat:');b=t.index('#endif // ZERO',a);cases=t[a:b];t=t[:a]+t[b:]
   t=edit(t,'#endif // ZERO\n      case vmIntrinsics::_dsin:', '#endif // ZERO\n'+cases+'      case vmIntrinsics::_dsin:')
  elif name.endswith('/zeroInterpreterGenerator.cpp'):
   t=edit(t,'    method_entry(java_lang_math_sin   );',''.join('    method_entry('+e+');\n' for e in entries)+'    method_entry(java_lang_math_sin   );')
   t=edit(t,'  case Interpreter::java_lang_math_sin     : // fall thru',''.join('  case Interpreter::'+e+':\n' for e in entries)+'    entry_point=generate_entry((address)ZeroInterpreter::bit_conversion_entry);break;\n\n  case Interpreter::java_lang_math_sin     : // fall thru')
  elif name.endswith('/zeroInterpreter_zero.hpp'):
   t=edit(t,'  static int empty_entry(Method* method, intptr_t UNUSED, TRAPS);','  static int empty_entry(Method* method, intptr_t UNUSED, TRAPS);\n  static int bit_conversion_entry(Method* method, intptr_t UNUSED, TRAPS);')
  else:
   body='''int ZeroInterpreter::bit_conversion_entry(Method* method, intptr_t UNUSED, TRAPS) {
  JavaThread* thread=THREAD;
  // Like existing Zero fast entries, no allocation, frame construction, VM
  // transition or safepoint occurs on the fast leaf path. Preserve debugger
  // events and process safepoints through the existing NATIVE slow entry.
  if (!UseFastEmptyMethods || SafepointMechanism::should_process(thread) ||
      thread->is_interp_only_mode()) return native_entry(method,0,THREAD);
  assert(method->is_static() && method->is_native(), "native static bit conversion");
  assert(method->size_of_parameters()==type2size[method->result_type()], "same Zero slot count");
  // STACK_INT/FLOAT use the same32-bit location; STACK_LONG/DOUBLE use the
  // same64-bit VMJavaVal64 location. Leaving those bytes and SP unchanged
  // preserves ALL raw bits, including negative zero, denormals and NaN payloads.
  return 0;
}

'''
   t=edit(t,'InterpreterFrame *InterpreterFrame::build(Method* const method, TRAPS) {',body+'InterpreterFrame *InterpreterFrame::build(Method* const method, TRAPS) {')
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t,encoding='utf-8')
 print(out)
if __name__=='__main__':main()
