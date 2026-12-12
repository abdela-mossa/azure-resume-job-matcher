"""Report suspect patterns by path/category only; never echo matching values."""
from pathlib import Path
import argparse,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
RULES={
 'private-key':re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
 'github-token':re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b'),
 'azure-account-key':re.compile(rb'AccountKey=[A-Za-z0-9+/]{40,}={0,2}'),
 'sas-signature':re.compile(rb'[?&]sig=[A-Za-z0-9%+/]{20,}'),
 'credential-assignment':re.compile(rb'(?im)(?:password|client_secret|access_token)\s*[=:]\s*[\"\x27][A-Za-z0-9+/=_-]{24,}[\"\x27]'),
 'personal-email':re.compile(rb'\b[A-Za-z0-9._%+-]+@(?:gmail|outlook|hotmail|yahoo)\.com\b',re.I),
 'personal-windows-path':re.compile(rb'[CD]:[/\\](?:Users[/\\](?!Public)|GBP[/\\]|Jobs[/\\]|Resume[/\\])',re.I),
}
def inspect(data,path):return [{'path':path,'category':k} for k,p in RULES.items() if p.search(data)]
def main(history=False):
    findings=[];count=0
    if history:
        lines=subprocess.check_output(['git','rev-list','--objects','--all'],cwd=ROOT).splitlines()
        for line in lines:
            parts=line.split(b' ',1)
            if len(parts)!=2:continue
            oid,path=parts
            if subprocess.check_output(['git','cat-file','-t',oid.decode()],cwd=ROOT).strip()!=b'blob':continue
            findings+=inspect(subprocess.check_output(['git','cat-file','blob',oid.decode()],cwd=ROOT),path.decode('utf-8','replace'));count+=1
    else:
        # Explicit public surface, including untracked review files; no private archives.
        folders=['web-app','azure-functions','database','infrastructure','samples','config','docs','tests','tools','.github']
        files=[ROOT/x for x in ['README.md','LICENSE','THIRD_PARTY_NOTICES.md','.gitignore','requirements-dev.txt']]
        for folder in folders:files+=list((ROOT/folder).rglob('*'))
        for p in files:
            if not p.is_file() or '__pycache__' in p.parts or 'node_modules' in p.parts or p.suffix in ('.pyc','.zip','.xlsx','.png','.pdf','.docx'):continue
            findings+=inspect(p.read_bytes(),p.relative_to(ROOT).as_posix());count+=1
    unique=[dict(path=p,category=c) for p,c in sorted({(x['path'],x['category']) for x in findings})]
    report={'scope':'git-history' if history else 'review-files','files_or_blobs':count,'findings':unique,'note':'Pattern review is not a guarantee that secrets never existed. Values are deliberately suppressed.'}
    print(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--history',action='store_true');a=p.parse_args();report=main(a.history)
    blocked=[x for x in report['findings'] if not a.history or x['category'] not in ('personal-email','personal-windows-path')]
    raise SystemExit(1 if blocked else 0)
