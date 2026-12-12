"""Check repository-relative Markdown links and image targets, without network calls."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
def main():
    errors=[];count=0
    for path in [ROOT/'README.md',*sorted((ROOT/'docs').rglob('*.md'))]:
        for value in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
            value=value.strip('<>').split('#')[0]
            if not value or '://' in value or value.startswith('mailto:'):continue
            count+=1
            if not (path.parent/value).exists():errors.append((path.relative_to(ROOT).as_posix(),value))
    if errors:raise SystemExit(str(errors))
    print('LOCAL_LINKS_PASS',count)
if __name__=='__main__':main()
