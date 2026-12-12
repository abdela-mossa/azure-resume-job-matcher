"""Run inside Dockerfile.build; outputs tested prebuilt Linux dependency ZIPs."""
from pathlib import Path
import hashlib,json,platform,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
def main():
    if sys.platform!='linux' or platform.machine()!='x86_64' or sys.version_info[:2]!=(3,13):raise SystemExit('Linux x86_64 Python 3.13 required')
    import pyodbc
    if 'ODBC Driver 18 for SQL Server' not in pyodbc.drivers():raise SystemExit('ODBC Driver 18 required')
    from tools.package import build
    output=ROOT/'dist';output.mkdir(exist_ok=True)
    for app in ('web-app','azure-functions'):
        build(app,output)
        with tempfile.TemporaryDirectory() as work:
            stage=Path(work)
            with zipfile.ZipFile(output/(app+'.zip')) as z:z.extractall(stage)
            dependencies=stage/'.python_packages/lib/site-packages'
            subprocess.run([sys.executable,'-m','pip','install','--no-compile','--target',str(dependencies),'-r',str(stage/'requirements.txt')],check=True)
            code='import sys;sys.path[:0]=sys.argv[1:];import emerald.documents,azure.identity,pyodbc;'
            code+='import app' if app=='web-app' else 'import function_app'
            subprocess.run([sys.executable,'-I','-B','-c',code,str(stage),str(dependencies)],cwd=work,check=True)
            entries={p.relative_to(stage).as_posix():p.read_bytes() for p in stage.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
            target=output/(app+'-linux.zip')
            with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
                for n,v in sorted(entries.items()):z.writestr(n,v)
            report={'app':app,'kind':'prebuilt-linux','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'files':{n:hashlib.sha256(v).hexdigest() for n,v in entries.items()},'sql_calls':0,'business_calls':0}
            (output/(app+'-linux-manifest.json')).write_text(json.dumps(report,indent=2))
            print(app,'LINUX_IMPORT_PROOF_PASS',report['sha256'])
if __name__=='__main__':main()
