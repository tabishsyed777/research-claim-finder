"""Run the independent release assessment once and retain every prediction."""
import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
from tempfile import TemporaryDirectory
from evaluate import QA,ROOT,cli,load,write

LABELS=['supports','contradicts','qualifies','insufficient_evidence']
def audit(rows):
    matrix={p:{t:0 for t in LABELS} for p in LABELS}
    for r in rows:matrix[r['output']['verdict']][r['verdict']]+=1
    wrong=lambda p:sum(matrix[p].values())-matrix[p][p]
    return dict(matrix=matrix,correct=sum(matrix[p][p] for p in LABELS),n=len(rows),
                critical_false_support=wrong('supports'),high_false_contradiction=wrong('contradicts'),
                wrong_qualification=wrong('qualifies'),recall_loss=wrong('insufficient_evidence'))
def run(out):
    if out.exists():raise SystemExit('Output exists. Select another directory for a replay.')
    for line in (QA/'freeze.sha256').read_text().splitlines():
        h,p=line.split(maxsplit=1)
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise ValueError('freeze mismatch')
    rows=load(QA/'heldout.json');assert len({x['claim'] for x in rows})==len(rows)>=55
    source={x['id']:x for x in load(ROOT/'data/papers.json')}
    out.mkdir(parents=True);mismatches=quotes=0
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/'idx';cli('build',ROOT/'data/papers.json','--db',db)
        for r in rows:
            r['output']=cli('check',r['claim'],'--db',db)
            for c in r['output']['citations']:
                quotes+=1
                mismatches+=c['quote'].encode()!=source[c['id']]['quote'].encode()
    report=audit(rows)
    report.update(quote_byte_mismatches=mismatches,quotes=quotes,inputs_sha256=hashlib.sha256((QA/'heldout.json').read_bytes()).hexdigest(),kinds=dict(Counter(r['kind'] for r in rows)))
    write(out/'cases.json',rows);write(out/'risk.json',report)
    print(report)
    return bool(mismatches or report['critical_false_support'] or report['high_false_contradiction'] or report['correct']/len(rows)<.85)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    raise SystemExit(run(p.parse_args().out))
