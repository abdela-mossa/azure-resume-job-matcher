from pathlib import Path
import sys,os,json,unittest
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parents[2];task=Path(__file__).parent;web=root
os.chdir(web);sys.path.insert(0,str(web));os.environ['EMERALD_M52_LOCAL_TESTS']='1'
import app,emerald.service
assert Path(app.__file__).resolve()==(web/'app.py').resolve()
assert web.resolve() in Path(emerald.service.__file__).resolve().parents
suite=unittest.TestSuite()
for name in ['tests.test_contact_web_gate','tests.test_contact_intake_gate','tests.test_pages','tests.test_upload']:
 suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
with (task/'web-checks.log').open('w',encoding='utf-8') as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
e={'run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped),'passed':r.wasSuccessful(),'web_source':'accepted deployed Web plus approved activation UI amendments','database':'existing disposable M52 only','azure_calls':0}
(task/'web-checks.json').write_text(json.dumps(e,indent=2));print(json.dumps(e))
if not r.wasSuccessful():print('\n'.join(t for _,t in r.failures+r.errors))
sys.exit(0 if r.wasSuccessful() else 1)
