"""Run publication checks against the published worker, not the private worktree."""
import os,sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'azure-functions'));sys.path.insert(1,str(ROOT))
sys.path.insert(2,str(ROOT/'database/import'))
if __name__=='__main__':
    scratch=ROOT/'.artifacts/test-temp';scratch.mkdir(parents=True,exist_ok=True);tempfile.tempdir=str(scratch)
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/unit'),top_level_dir=str(ROOT))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
