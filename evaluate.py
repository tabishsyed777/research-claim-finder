"""Replay labeled claims through the public CLI; exit nonzero on gate failures."""
import concurrent.futures
import hashlib
import json
import math
from pathlib import Path
import resource
from statistics import mean,median
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
from time import perf_counter,process_time
from unittest.mock import patch
import finder

ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
def load(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def percentile(v):return {'p50':median(v),'p95':sorted(v)[math.ceil(.95*len(v))-1]}
def cli(*args):
    p=subprocess.run([sys.executable,'-I',str(ROOT/'finder.py'),*map(str,args)],capture_output=True,text=True,check=True,timeout=12)
    return json.loads(p.stdout) if p.stdout else None

def evaluate(name,gold,corpus,db):
    refs={r['id']:r for r in corpus}
    stats={k:[] for k in ('recall5','precision5','mrr','ndcg5','context_relevance','answer_relevance','faithfulness','citation_accuracy','refusal')}
    rows=[];latency=[]
    for case in gold:
        start=perf_counter();a=cli('check',case['claim'],'--db',db);latency.append((perf_counter()-start)*1000)
        relevant=set(case['relevant']);hits=a['retrieved'][:5];cites={c['id'] for c in a['citations']}
        ok=a['verdict']==case['verdict'] and cites==relevant
        if relevant:
            ranked=[int(i in relevant) for i in hits];num=sum(ranked)
            stats['recall5'].append(num/len(relevant));stats['precision5'].append(num/5)
            stats['context_relevance'].append(num/max(1,len(hits)))
            stats['mrr'].append(next((1/i for i,v in enumerate(ranked,1) if v),0))
            ideal=sum(1/math.log2(2+i) for i in range(min(len(relevant),5)))
            stats['ndcg5'].append(sum(v/math.log2(i+2) for i,v in enumerate(ranked))/ideal)
        else:stats['refusal'].append(ok)
        if cites:
            stats['answer_relevance'].append(cites==relevant)
            exact=[]
            for c in a['citations']:
                source=refs.get(c['id'],{})
                same=all(c[k]==source.get(k) for k in ('quote','paper','url','scope'))
                exact.append(same);stats['citation_accuracy'].append(same and c['id'] in relevant)
            stats['faithfulness'].append(all(exact) and a['verdict']==case['verdict'])
        rows.append(dict(**case,output=a,correct=ok))
    metrics={k:mean(v) if v else None for k,v in stats.items()}
    metrics['false_supports']=sum(r['output']['verdict']=='supports' and r['verdict']!='supports' for r in rows)
    metrics['accuracy']=mean(r['correct'] for r in rows)
    metrics['hallucination_rate']=1-metrics['faithfulness'] if stats['faithfulness'] else None
    write(QA/(name+'-cases.json'),rows)
    return dict(correct=sum(r['correct'] for r in rows),total=len(rows),metrics=metrics,cli_ms=percentile(latency))

def run():
    for line in (QA/'freeze.sha256').read_text().splitlines():
        sha,p=line.split(maxsplit=1)
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=sha:raise ValueError('freeze mismatch')
    papers=load(ROOT/'data/papers.json');gold=load(QA/'gold.json');g=load(QA/'gates.json')
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/'corpus.json';db=Path(tmp)/'index.sqlite';write(src,papers)
        cli('build',src,'--db',db)
        report={'gold':evaluate('gold',gold,papers,db),'challenge':evaluate('challenge',load(QA/'challenge.json'),papers,db)}
        read_ms=[];rank_ms=[];total_ms=[];decision_ms=[]
        def timed(fn,dst):
            def wrapper(*a,**kw):
                start=perf_counter()
                try:return fn(*a,**kw)
                finally:dst.append((perf_counter()-start)*1000)
            return wrapper
        with patch.object(finder,'snapshot',timed(finder.snapshot,read_ms)),patch.object(finder,'candidates',timed(finder.candidates,rank_ms)):
            for case in gold:
                ri,si=len(rank_ms),len(read_ms);start=perf_counter()
                finder.assess(case['claim'],db);ms=(perf_counter()-start)*1000;total_ms.append(ms)
                decision_ms.append(ms-sum(read_ms[si:])-sum(rank_ms[ri:]))
        report['stage_ms']={k:percentile(v) for k,v in [('source_validation',read_ms),('fts',rank_ms),('remaining_query_work',decision_ms),('total',total_ms)]}
        for i in range(2000):
            # Same metric and benchmark; different subject. Synthetic rows never represent real paper results.
            papers.append(dict(papers[i%10],id=f'fixture-{i}',paper='Synthetic load fixture',url='https://example.org/fixture',
                subject=f'FixtureModel{i}',quote='Fixture observation: '+papers[i%10]['value']+' in this condition.'))
        write(src,papers);cli('build',src,'--db',db)
        report['scale']=evaluate('scale',gold,papers,db);report['scale']['passages']=len(papers)
        barrier=threading.Barrier(50)
        def worker(_):
            barrier.wait(timeout=20);t=perf_counter();a=finder.assess(gold[0]['claim'],db)
            return (perf_counter()-t)*1000,a['verdict']==gold[0]['verdict']
        t=process_time()
        with concurrent.futures.ThreadPoolExecutor(50) as pool:results=list(pool.map(worker,range(50)))
        report['load']=dict(correct=sum(ok for _,ok in results),workers=50,ms=percentile([ms for ms,_ in results]),
            cpu_seconds=process_time()-t,peak_process_rss_linux_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    failures=[]
    for name in ('gold','scale','challenge'):
        if report[name]['metrics']['false_supports']>load(QA/'risk-gates.json')['false_supports_max']: failures.append(name+' CRITICAL false support')
        for m in ('accuracy','recall5','faithfulness','citation_accuracy','refusal'):
            val=report[name]['metrics'][m]
            if val is None or val<g[m+'_min']:failures.append(name+' '+m)
    if report['gold']['metrics']['accuracy']-report['scale']['metrics']['accuracy']>g['scale_drop_max'] or report['scale']['cli_ms']['p95']>g['scale_p95_ms_max']:failures.append('scale budget')
    if report['load']['correct']!=50:failures.append('load')
    base=QA/'baseline.json'
    if base.exists():
        for name,metrics in load(base).items():
            for k,v in metrics.items():
                now=report[name]['metrics'][k]
                if (now-v)*(1 if k!='hallucination_rate' else -1)<-1e-12:failures.append(name+' regression '+k)
    report['failures']=failures;write(QA/'results.json',report);print(failures)
    return bool(failures)
if __name__=='__main__':sys.exit(run())
