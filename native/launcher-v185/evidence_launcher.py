"""A JVM exit hook and a shell exit are different from a verified launcher return."""
from evidence import evaluate as game_evaluate,strict
def evaluate(raw,delivery,run):
 r=game_evaluate(raw,delivery,run)
 row=r['records'].get('minecraft-exit.json',{})
 log=raw.get('v185-'+run+'-minecraft.log',b'').decode('utf-8',errors='replace')
 matched=all(type(row.get(k))is str and row[k]==v for k,v in dict(appVersion='1.85',buildId=delivery['buildId'],runId=run).items())
 r['normalMinecraftExitHookObserved']=bool(r['normalGameplayModeVerified']and matched and row.get('status')=='actual_jvm_exit_hook'and type(row.get('requestedExitCode'))is int and row['requestedExitCode']==0 and'Stopping!'in log)
 r['allDimensionsSavedTextObserved']='All dimensions are saved'in log
 r['normalExitToPS4ShellObserved']=r['normalExitEvidence']
 r['launcherReturnLifecycleVerified']=False
 r['launcherLifecycleScope']='A successful self LoadExec may replace the old shell-exit trace. Correlate lifecycle snapshot and fresh frontend/game observations; exit-hook text alone is not a certified return.'
 return r
