"""Run targeted mutants in independent temporary workspaces."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
changes=[
 ('invert numerical comparison','return OPS[op](observed,target)','return not OPS[op](observed,target)'),
 ('weaken strict bound',"'>'"+':operator.gt',"'>'"+':operator.ge'),
 ('drop unit check',"if not re.search(r'%|\\bpercent\\b',rest):continue","if False:continue"),
 ('erase qualification',"'qualifies' if valid and universal","'supports' if valid and universal"),
 ('reverse polarity',"same=direction==r['value']","same=direction!=r['value']"),
 ('drop conflict evidence',"else 'conflicting_evidence'","else 'supports'"),
 ('skip stale check',"snapshot(Path(meta[0][0]))[1]!=meta[0][1]","False"),
 ('ignore duplicate conflict',"if r['id'] in seen and seen[r['id']]!=r:","if False:")]
src=(ROOT/'finder.py').read_text();rows=[]
for name,old,new in [('control','',''),*changes]:
    with TemporaryDirectory() as tmp:
        target=Path(tmp)
        shutil.copy(ROOT/'rag_language.py',target/'rag_language.py')
        for directory in ('tests','data'):
            shutil.copytree(ROOT/directory,target/directory,ignore=shutil.ignore_patterns('__pycache__'))
        if old and src.count(old)!=1:raise ValueError(name)
        (target/'finder.py').write_text(src.replace(old,new,1) if old else src)
        p=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=target,text=True,capture_output=True,timeout=30)
        evidence=[line for line in p.stderr.splitlines() if line.startswith(('FAIL:','ERROR:'))]
        if name=='control' and p.returncode: raise RuntimeError(p.stderr)
        rows.append(dict(name=name,status=('killed' if p.returncode and evidence else 'survived') if old else 'clean',evidence=evidence))
(ROOT/'qa/mutations.json').write_text(json.dumps(rows,indent=2))
print([(r['name'],r['status']) for r in rows])
sys.exit(any(r['status']=='survived' for r in rows))
