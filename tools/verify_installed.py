"""Read-only SSH source check. Supply the matching manifest, not a historical one."""
from pathlib import Path
import argparse,hashlib,json
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);a=p.parse_args()
    root=a.root.resolve();data=json.loads(a.manifest.read_text());files=data['files'];missing=[];different=[]
    for name,expected in files.items():
        target=(root/name).resolve()
        if not target.is_relative_to(root):raise SystemExit('Unsafe manifest path')
        if not target.is_file():missing.append(name)
        elif hashlib.sha256(target.read_bytes()).hexdigest()!=expected:different.append(name)
    print(json.dumps({'status':'PASS' if not missing and not different else 'HOLD','expected':len(files),'matched':len(files)-len(missing)-len(different),'missing':len(missing),'different':len(different),'service_calls':0}))
    raise SystemExit(0 if not missing and not different else 1)
if __name__=='__main__':main()
