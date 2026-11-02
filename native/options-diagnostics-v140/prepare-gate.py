"""Derive exact option delta validation; preserve the real historical TCP gate."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
target=Path(__file__).with_name('delivery-gate.py');assert not target.exists()
text=(ROOT/'native/tcp-diagnostics-v139/delivery-gate.py').read_text().replace('1.39','@NEW@').replace('1.38','1.39').replace('@NEW@','1.40').replace('v139','@NEW_TAG@').replace('v138','v139').replace('@NEW_TAG@','v140')
text=text.replace('tcp','options').replace('Tcp','Options')
def edit(a,b,count=1):
 global text
 assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
edit("    selector_native=read(native['baselineSelector'])\n","")
text=text.replace('4415','@NEW_COUNT@').replace('4398','4415').replace('@NEW_COUNT@','4417')
edit('strict_linked_current_vm_with_seventeen_options_bindings','strict_linked_current_vm_with_two_socket_option_bindings')
edit("len(runtime['addedBindings'])==17","len(runtime['addedBindings'])==2")
start=text.index("    require(native['status']=='compiled_pinned_options_closure_with_preserved_selector_units'")
end=text.index("    require(reference['status']",start)
text=text[:start]+"""    require(native['status']=='compiled_pinned_socket_option_jni_and_bsd_helpers' and native['bindingCount']==2 and native['nativeBindings']==runtime['addedBindings'] and native['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962','Wrong actual option bodies')
    require(not native['productionBodiesChanged'] and native['lingerBytes']==8 and native['lingerOffsets']==dict(l_onoff=0,l_linger=4) and native['socklenBytes']==4 and not native['sysctlHeaderAvailable'] and len(native['upstreamFunctions'])==4,'Wrong option ABI/source/fallback scope')
    require(runtime['nativeArchives']==[native['archive']],'Wrong added option archive')
"""+text[end:]
edit('passed_actual_options_bodies_with_real_jni_source_addresses_and_injected_os','passed_actual_socket_option_and_bsd_helper_bodies_with_real_jni')
edit("reference['checks']==280","reference['checks']==255")
edit("len(reference['productionJniBodies'])==26","len(reference['productionBodies'])==4")
edit('compiled_target_options_fixture_and_checked_host_loopback_logic','compiled_target_options_fixture_and_checked_host_socket_logic')
edit("session['optionsExpectedChecks']==32","session['optionsExpectedChecks']==41")
edit("and probe['hostLoopbackUsed']","and probe['hostSocketsUsed'] and not probe['hostLoopbackUsed']")
text=text.replace("native['addedBindings']","native['nativeBindings']")
edit("    replacements[runtime['replacedArchive']['path']]=native['archive']['path']\n","")
edit("    expected.insert(expected.index(session['activeJvmArchive']['path']),session['optionsSessionObject']['path'])","    index=expected.index(session['activeJvmArchive']['path']);expected[index:index]=[session['optionsSessionObject']['path'],native['archive']['path']]")
edit(" and runtime['replacedArchive']['path'] not in link"," and link.count(prior['nativeArchives'][0]['path'])==1")
edit('native/selector-diagnostics-v139/delivery-gate.py','native/tcp-diagnostics-v139/delivery-gate.py')
text=text.replace('TCP','socket-option').replace('preserved139_selector_gate','preserved139_tcp_gate')
target.write_text(text)
print(target)
