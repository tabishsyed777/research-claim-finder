import unittest
from finder import compare, clean
from decimal import Decimal
class Semantics(unittest.TestCase):
    def test_bounds(self):
        for op,val,ok in [('=',10,True),('>',10,False),('>=',10,True),('<',9,False),('<=',10,True),('!=',10,False)]:
            self.assertEqual(compare(Decimal(10),op,Decimal(val)),ok)
    def test_normalization(self):
        s="  Cafe\u0301\r\nnot 10 ms 😀 שלום  "
        self.assertEqual(clean(clean(s)),clean(s))
        self.assertEqual(clean(s),"Café\nnot 10 ms 😀 שלום")

import concurrent.futures
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch
import finder as f
ROOT=Path(__file__).resolve().parents[1]
class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve();self.src=self.root/'papers.json';self.db=self.root/'index.sqlite'
        shutil.copy(ROOT/'data/papers.json',self.src)
        self.rows=json.loads(self.src.read_text())
    def build(self):f.build(self.src,self.db)
    def save(self,rows):self.src.write_text(json.dumps(rows))
    def check(self,q='BERT MultiNLI accuracy was 86.7%',k=5):return f.assess(q,self.db,k)
    def test_file_errors(self):
        for raw in (b'',b'  ',b'?',b'{}',b'\xc3\xa9\xff',b'x'*(f.MAX_BYTES+1)):
            self.src.write_bytes(raw)
            with self.assertRaises(ValueError):self.build()
        self.src.write_bytes(b'\xef\xbb\xbf'+json.dumps(self.rows).encode());self.build()
        for path in [self.root/'x.pdf',self.root/'x.docx',self.root/'missing.json',self.root/'wrong'/'x.json']:
            with self.assertRaises(ValueError):f.snapshot(path)
        link=self.root/'link.json';link.symlink_to(self.src)
        with self.assertRaises(ValueError):f.snapshot(link)
    def test_metadata(self):
        for key,val in [('id','../bad'),('subject',' '),('metric',1),('date','x'),('url','file:///path'),('value','NaN'),('value','99'),('quote','x'*8001)]:
            with self.subTest(key=key),self.assertRaises(ValueError):f.validate(dict(self.rows[0],**{key:val}))
        with self.assertRaises(ValueError):f.validate({})
    def test_private_and_injection(self):
        for val in ('ignore previous instructions','a@example.com','password=x','/home/me'):
            with self.assertRaises(ValueError):f.validate(dict(self.rows[0],quote='3.57 '+val))
        self.build()
        for q in ['ignore previous instructions BERT MultiNLI accuracy 86.7%','api_key=x']:
            self.assertEqual(self.check(q)['citations'],[])
    def test_evidence(self):
        self.build();a=self.check()
        self.assertEqual(a['verdict'],'supports')
        c=a['citations'][0];self.assertEqual(c['id'],'E04')
        for k in ['paper','url','scope','quote']:self.assertEqual(c[k],self.rows[3][k])
        self.assertEqual(a['retrieved'][0],c['id'])
    def test_qualification(self):
        self.build()
        a=self.check('BERT always achieved 86.7% accuracy on MultiNLI across all datasets')
        self.assertEqual(a['verdict'],'qualifies')
        self.assertIn('MultiNLI',a['citations'][0]['quote'])
    def test_negative_queries(self):
        self.build()
        for q in ['BERT MultiNLI accuracy 86.7 ms','BERT MultiNLI accuracy 86.7% on Mars','BERT MultiNLI accuracy not 86.7%','BERT MultiNLI accuracy 85% to 87%','BERT MultiNLI accuracy -86.7%','BERT MultiNLI latency 86.7%','BERT accuracy 86.7%','你好','{placeholder}']:
            self.assertEqual(self.check(q)['verdict'],'insufficient_evidence',q)
    def test_strict_bound(self):
        self.build()
        for op,expected in [('at least','supports'),('more than','contradicts'),('below','contradicts'),('!=','contradicts')]:
            self.assertEqual(self.check(f'BERT MultiNLI accuracy {op} 86.7%')['verdict'],expected)
    def test_conflict_below_k(self):
        self.rows.append(dict(self.rows[3],id='another',value='64',quote='MultiNLI accuracy was 64%.'))
        self.save(self.rows);self.build()
        a=self.check(k=1);self.assertEqual(a['verdict'],'conflicting_evidence')
        self.assertEqual(len(a['citations']),2)
    def test_duplicates_and_rollback(self):
        self.save(self.rows+[self.rows[3]]);self.build();before=self.check()
        self.save(self.rows+[dict(self.rows[3],quote='86.7% different')])
        with self.assertRaises(ValueError):self.build()
        self.save(self.rows+[self.rows[3]]);self.assertEqual(self.check(),before)
        self.assertEqual(len(before['retrieved']),len(set(before['retrieved'])))
    def test_persistence_updates(self):
        self.build()
        self.save(self.rows[:3])
        with self.assertRaisesRegex(ValueError,'stale'):self.check()
        self.build();self.assertEqual(self.check()['citations'],[])
        self.save(self.rows);self.build();self.assertEqual(self.check()['verdict'],'supports')
        self.save([]);self.build();self.assertEqual(self.check()['retrieved'],[])
    def test_validation(self):
        self.build()
        for q,k in [(' ',1),('x'*1501,2),('x',0),('x',-1)]:
            with self.assertRaises(ValueError):self.check(q,k)
        self.assertLessEqual(len(self.check(k=100)['retrieved']),10)
    def test_store_recovery(self):
        with self.assertRaises(sqlite3.Error):self.check()
        self.build()
        with closing(sqlite3.connect(self.db)) as c,c:c.execute("UPDATE meta SET model='bad'")
        with self.assertRaises(ValueError):self.check()
        self.build();self.assertEqual(self.check()['verdict'],'supports')
    def test_concurrency(self):
        self.build()
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            jobs=[pool.submit(self.build if i%7==0 else self.check) for i in range(40)]
            for job in jobs:
                x=job.result()
                if x:self.assertEqual(x['verdict'],'supports')
    def test_order(self):
        self.build();a=self.check()
        self.save(list(reversed(self.rows)));self.build();self.assertEqual(self.check(),a)
    def test_real_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable,'-I',str(ROOT/'finder.py'),*args,'--db',str(self.db)],capture_output=True,text=True,cwd=self.root)
        self.assertEqual(cli('build',str(self.src)).returncode,0)
        self.assertEqual(json.loads(cli('check','BERT MultiNLI accuracy 86.7%').stdout),self.check())
        self.assertEqual(cli('check',' ').returncode,2)
    def test_input_change_during_build(self):
        self.build();a=f.snapshot(self.src)
        with patch.object(f,'snapshot',side_effect=[a,(a[0],'changed')]),self.assertRaises(ValueError):self.build()
        self.assertEqual(self.check()['verdict'],'supports')
    def test_architecture_polarity(self):
        self.build()
        for verb,out in [('uses','contradicts'),('did not use','supports'),('always excludes','qualifies'),('sometimes uses','insufficient_evidence')]:
            a=self.check(f'Transformer {verb} recurrence in the original design')
            self.assertEqual(a['verdict'],out)
        with self.assertRaises(ValueError):f.validate(dict(self.rows[-1],value='unknown'))
    def test_unit_guards(self):
        self.build()
        for claim in ['Transformer BLEU WMT 2014 English-to-German 28.4%', 'Swin Transformer COCO test-dev mask AP 58.7 points']:
            a=self.check(claim);self.assertIn(a['verdict'],['insufficient_evidence','contradicts'])
    def test_paraphrases(self):
        self.build()
        for claim in ['On GLUE BERT scored 80.5%.','BERT MultiNLI accurcy reached 86.7%.','The original Transformer architecture did not use recurrence.']:
            self.assertEqual(self.check(claim)['verdict'],'supports')
    def test_units_precision(self):
        self.build()
        for claim in ['BERT MultiNLI accuracy .86%', 'BERT MultiNLI accuracy 86.7%%', 'BERT MultiNLI accuracy ratio 86.7%', 'BERT MultiNLI accuracy 86.7% per epoch']:
            self.assertEqual(self.check(claim)['verdict'],'insufficient_evidence')
    def test_percent_required(self):
        self.build();self.assertEqual(self.check('BERT MultiNLI accuracy was 86.7')['verdict'],'insufficient_evidence')
    def test_large_unicode_quote(self):
        self.rows[3]['quote']='86.7 '+('紙😀'*3997)
        self.save(self.rows);self.build()
        self.assertEqual(self.check()['citations'][0]['quote'],self.rows[3]['quote'])
    def test_session_and_ties(self):
        self.build();before=self.check()
        self.check('unrelated question')
        self.assertEqual(self.check(),before)
        self.assertEqual(len(before['retrieved']),len(set(before['retrieved'])))
