from pathlib import Path
import os,sys,json,unittest
root=Path(__file__).resolve().parents[2];task=root/'scripts/contact_activation_local'
sys.path.insert(0,str(root));sys.path.insert(0,str(root/'releases/contact-activation/functions'))
os.environ.update(EMERALD_M54_LOCAL='1',EMERALD_M57_TEXT_LOCAL='1',EMERALD_M5_FINAL_LOCAL='1',EMERALD_M57_OD_LOCAL='1',EMERALD_M5_ACTIVATION_LOCAL='1')
import emerald.service,emerald.repository,azure_functions.function_app
for module in (emerald.service,emerald.repository,azure_functions.function_app):
 assert (root/'releases/contact-activation/functions').resolve() in Path(module.__file__).resolve().parents
suite=unittest.TestSuite()
for name in ['tests.test_support_activation_gate.ActivationGate','tests.test_support_final_acceptance.FinalAcceptanceGate','tests.test_outbox_stage_diagnostics.OutboxStageDiagnostics']:
 suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
with (task/'focused-checks.log').open('w',encoding='utf-8') as f: result=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
e={'run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'passed':result.wasSuccessful(),'database':'EmeraldRSJM_M5_Activation_Disposable_20261119','source':'asserted frozen candidate','boards':'controlled double','transient_errors':'simulated at SELECT over real ODBC connections','azure_calls':0}
(task/'focused-checks.json').write_text(json.dumps(e,indent=2));print(json.dumps(e))
if not result.wasSuccessful(): print('\n'.join(t for _,t in result.failures+result.errors))
sys.exit(0 if result.wasSuccessful() else 1)
