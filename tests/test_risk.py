import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import finder

ROOT=Path(__file__).resolve().parents[1]
class RiskTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name).resolve()/'index.sqlite'
        self.src=ROOT/'data/papers.json'
        finder.build(self.src,self.db)
    def cli(self,*args):
        return subprocess.run([sys.executable,'-I',str(ROOT/'finder.py'),*map(str,args)],capture_output=True,text=True,timeout=10)
    def refused(self,db=None):
        out=self.cli('check','BERT MultiNLI accuracy 86.7%','--db',db or self.db)
        self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,'')
        self.assertRegex(out.stderr,'checksum|malformed|oversized|traversal')
    def test_tamper_number(self):
        with sqlite3.connect(self.db) as c:c.execute("update evidence set record=replace(record,'86.7','89.7') where id='E04'")
        self.refused()
    def test_tamper_deletion(self):
        with sqlite3.connect(self.db) as c:c.execute("delete from evidence where id='E04'")
        self.refused()
    def test_tamper_swapped_ids(self):
        with sqlite3.connect(self.db) as c:c.execute("update evidence set id=case id when 'E04' then 'E03' else 'E04' end where id in ('E03','E04')")
        self.refused()
    def test_tamper_duplicate(self):
        with sqlite3.connect(self.db) as c:c.execute("insert into evidence select * from evidence where id='E04'")
        self.refused()
    def test_stale_digest(self):
        self.db.with_name(self.db.name+'.sha256').write_text('0'*64);self.refused()
    def test_malformed(self):
        self.db.write_bytes(b'bad file');self.refused()
    def test_oversized(self):
        with self.db.open('ab') as f:f.truncate(finder.INDEX_LIMIT+1)
        self.refused()
    def test_traversal(self):
        parent=self.db.parent
        (parent/'sub').mkdir()
        self.refused(parent/'sub'/'..'/self.db.name)
        out=self.cli('build',parent/'sub'/'..'/'foo.json','--db',self.db)
        self.assertEqual(out.returncode,2);self.assertIn('traversal',out.stderr)
    def test_original_bytes(self):
        rows=json.loads(self.src.read_text());rows[3]['quote']='  e\u0301\r\n'+rows[3]['quote']+'  '
        src=self.db.parent/'original.json';src.write_text(json.dumps(rows))
        finder.build(src,self.db)
        out=json.loads(self.cli('check','BERT MultiNLI accuracy 86.7%','--db',self.db).stdout)
        self.assertEqual(out['citations'][0]['quote'].encode(),rows[3]['quote'].encode())
    def test_numeric_and_context(self):
        cases={
          'supports':['86.70%','at least 86.7%','exactly 86.7%','did not exceed 86.7%','about 87%','between 86% and 87%'],
          'contradicts':['87.6%','above 86.7%','about 86%','0.867%'],
          'insufficient_evidence':['0.867','86.7 percentage points','86.7 percent points','86.7% on the test split','86.7% for BERT-large','86.7% because of pretraining','86.7% state-of-the-art','86.7% per the FakeBERT paper']}
        for label,suffixes in cases.items():
            for suffix in suffixes:
                with self.subTest(suffix=suffix):self.assertEqual(finder.assess('BERT MultiNLI accuracy '+suffix,self.db)['verdict'],label)
        for q in ['BERT MNLI F1 86.7%','BERT QQP accuracy 86.7%','RoBERTa outperforms BERT on MultiNLI accuracy','DeBERTa MNLI accuracy 86.7%']:
            self.assertEqual(finder.assess(q,self.db)['verdict'],'insufficient_evidence')
    def test_alias_and_shared_language(self):
        for q in ['BERT Multi-Genre NLI accuracy 86.70%','BERT ने MNLI पर 86.7 प्रतिशत सटीकता प्राप्त की']:
            self.assertEqual(finder.assess(q,self.db)['verdict'],'supports')
