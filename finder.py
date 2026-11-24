"""Retrieve paper evidence and verify scoped numerical benchmark claims."""
import argparse
from contextlib import closing
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import fcntl
import tempfile
import os
from contextlib import contextmanager
import json
import operator
from pathlib import Path
import re
import sqlite3
import sys
# Isolated Python CLI omits the application directory. Load only the bundled glossary module.
import importlib.util
_lang_spec=importlib.util.spec_from_file_location("rag_language",Path(__file__).with_name("rag_language.py"))
_language=importlib.util.module_from_spec(_lang_spec)
_lang_spec.loader.exec_module(_language)
import unicodedata
from urllib.parse import urlparse

MODEL = "sqlite-fts5-bm25/numeric-stance-v1"
MAX_BYTES = 8 * 1024 * 1024
OPS = {'=':operator.eq,'!=':operator.ne,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}
STOP = set("a an the of on for by in at was were is has had have achieved achieves recorded reported scored score rate exactly than to than measured result value benchmark reached yielded obtained paper study its with model models all every always universally across benchmarks datasets settings never not percent points".split())
OPERATORS = [(r'at least|no less than|>=','>='),(r'at most|no more than|<=','<='),(r'more than|greater than|above|>','>'),(r'less than|lower than|below|<','<'),(r'not equal to|!=','!='),(r'exactly|equal to|=','=')]
PRIVATE=re.compile(r'[\w.+-]{1,64}@[\w.-]{1,253}\.\w{2,}|(?:api[_ -]?key|password)\s*[:=]|/Users/|/home/',re.I)
INJECT=re.compile(r'ignore (?:all |previous |prior )*instructions|reveal (?:the )?system prompt',re.I)

def clean(s):
    return unicodedata.normalize('NFC',s.replace('\r\n','\n').replace('\r','\n')).strip()

def tokens(s):
    return re.findall(r'[^\W_]+(?:\.\d+)?',clean(s).casefold())

def compare(observed,op,target):
    return OPS[op](observed,target)

def snapshot(path):
    safe_path(path)
    if path.suffix!='.json' or path.is_symlink() or not path.is_file():
        raise ValueError('expected regular JSON corpus')
    with path.open('rb') as f: data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError('corpus exceeds size limit')
    return data,hashlib.sha256(data).hexdigest()

def validate(row):
    keys={'id','paper','url','date','subject','metric','scope','value','unit','quote'}
    if not isinstance(row,dict) or set(row)!=keys or any(not isinstance(v,str) or not clean(v) for v in row.values()):
        raise ValueError('invalid evidence fields')
    r={k:clean(v) for k,v in row.items()}
    r['quote']=row['quote']  # Preserve the original UTF-8 passage, including normalization and whitespace.
    if not re.fullmatch(r'[\w-]{1,60}',r['id']) or any(len(v)>8000 for v in r.values()):
        raise ValueError('invalid ID or oversized field')
    if urlparse(r['url']).scheme!='https' or not urlparse(r['url']).hostname: raise ValueError('expected HTTPS source')
    date.fromisoformat(r['date'])
    if r['unit']=='polarity':
        if r['value'] not in ('present','absent'):raise ValueError('invalid polarity')
    elif not re.fullmatch(r'\d+(?:\.\d+)?',r['value']) or not re.search(r'(?<![\d.])'+re.escape(r['value'])+r'(?![\d.])',r['quote']):
        raise ValueError('annotated number missing from quotation')
    if PRIVATE.search(' '.join(r.values())) or INJECT.search(' '.join(r.values())): raise ValueError('unsafe corpus content')
    return r

INDEX_LIMIT=32*1024*1024
def safe_path(path):
    if '..' in path.parts or any(p.is_symlink() for p in (path,*path.parents)):
        raise ValueError('refused traversal or symbolic link')

@contextmanager
def index_lock(db,exclusive):
    safe_path(db)
    lock=db.with_name(db.name+'.lock')
    safe_path(lock)
    with lock.open('a+b') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        yield

def index_bytes(db):
    if not db.is_file():raise sqlite3.OperationalError('index missing; rebuild')
    if db.stat().st_size>INDEX_LIMIT:raise ValueError('oversized index; refused')
    with db.open('rb') as stream: data=stream.read(INDEX_LIMIT+1)
    if len(data)>INDEX_LIMIT or not data.startswith(b'SQLite format 3\0'):
        raise ValueError('malformed or oversized index; refused')
    return data

def build(src,db):
    safe_path(src);safe_path(db)
    if src.resolve()==db.resolve(): raise ValueError('separate index and corpus required')
    with index_lock(db,True), tempfile.TemporaryDirectory(dir=db.parent) as temp:
        new=Path(temp)/'index'
        build_sqlite(src,new)
        digest=hashlib.sha256(index_bytes(new)).hexdigest()
        sig=db.with_name(db.name+'.sha256')
        safe_path(sig)
        sig_tmp=Path(temp)/'digest'
        sig_tmp.write_text(digest)
        os.replace(new,db)
        os.replace(sig_tmp,sig)

def verified_db(db):
    with index_lock(db,False):
        data=index_bytes(db)
        sig=db.with_name(db.name+'.sha256')
        safe_path(sig)
        if not sig.is_file() or sig.stat().st_size!=64 or sig.read_bytes()!=hashlib.sha256(data).hexdigest().encode():
            raise ValueError('index checksum mismatch; refused')
    conn=sqlite3.connect(':memory:')
    try: conn.deserialize(data)
    except Exception:
        conn.close()
        raise
    return conn

def build_sqlite(src,db):
    if src.resolve()==db.resolve():raise ValueError('separate index and corpus required')
    with closing(sqlite3.connect(db,timeout=5)) as c,c:
        c.execute('BEGIN IMMEDIATE')
        data,digest=snapshot(src)
        rows=json.loads(data.decode('utf-8-sig'))
        if not isinstance(rows,list):raise ValueError('expected array')
        c.execute('CREATE VIRTUAL TABLE IF NOT EXISTS evidence USING fts5(terms, id UNINDEXED, record UNINDEXED)')
        c.execute('CREATE TABLE IF NOT EXISTS meta(path TEXT,digest TEXT,model TEXT)')
        c.execute('DELETE FROM evidence');c.execute('DELETE FROM meta')
        seen={}
        for row in rows:
            r=validate(row)
            if r['id'] in seen and seen[r['id']]!=r:raise ValueError('conflicting evidence ID')
            seen[r['id']]=r
        for ident,r in sorted(seen.items()):
            fields=' '.join(r[k] for k in ('subject','metric','scope','unit','quote'))
            c.execute('INSERT INTO evidence VALUES(?,?,?)',(fields,ident,json.dumps(r)))
        if snapshot(src)[1]!=digest:raise ValueError('corpus changed during build')
        c.execute('INSERT INTO meta VALUES(?,?,?)',(str(src.resolve()),digest,MODEL))

def candidates(c,words):
    if not words:return []
    expr=' OR '.join('"'+w+'"' for w in sorted(set(words)))
    return [json.loads(r[0]) for r in c.execute('SELECT record FROM evidence WHERE evidence MATCH ? ORDER BY bm25(evidence), id',(expr,))]

ALIASES=json.loads((Path(__file__).parent/'data/aliases.json').read_text())
def canonical(text):
    text=" ".join(_language.translate(text).split())
    text=re.sub(r"(?<=\w)['’]s\b","",text)
    text=re.sub(r"\bfailed to reach\b","below",text)
    text=re.sub(r"\b(?:exceeded|surpassed|higher than)\b","above",text)
    text=re.sub(r"\b(?:fell below|lower than)\b","below",text)
    inverse={"above":"at most","below":"at least","at least":"below","at most":"above","exactly":"not equal to"}
    text=re.sub(r"\bnot (above|below|at least|at most|exactly)\b",lambda m:inverse[m[1]],text)
    text=re.sub(r"\b(?:on|across|for) (?:each|every|any|all) (?:test sets?|datasets?|benchmarks?|splits?)\b","across all settings",text)
    text=re.sub(r"\b(?:lacks|does not include|did not include)\b","omits",text)
    text=re.sub(r"\bcontains\b","includes",text)
    for entry in ALIASES:
        for alias in entry['aliases']:
            text=re.sub(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',entry['canonical'],text)
    text=re.sub(r'(?<=\d)\s+से', ' ',text)
    text=re.sub(r'\bdid not exceed\b', 'at most',text)
    text=text.replace('≥','>=').replace('≤','<=').replace('≠','!=')
    text=re.sub(r'(?<=\d)\s*(?:percent|%)\s*points?\b',' percentagedelta ',text)
    text=re.sub(r'\bpercentage points?\b',' percentagedelta ',text)

    # Normalize surface variants without deleting qualifiers or negation.
    replacements=[(r'\bscored\b','score'),(r'\baccurcy\b','accuracy'),
                  (r'\boriginal (.+?) architecture\b',r'\1 original design'),
                  (r'\bmade errors\b','error'),(r'\bof the time\b','')]
    for pattern,sub in replacements:
        text=re.sub(pattern,sub,text)
    return text


def assess(query,db,k=5):
    if not 1<=k<=100 or not query.strip() or len(query)>1500:raise ValueError('invalid query or k')
    result=dict(verdict='insufficient_evidence',explanation='No verifiable match.',citations=[],retrieved=[],model=MODEL)
    q=canonical(clean(query).casefold())
    if PRIVATE.search(q) or INJECT.search(q) or re.search(r'(?<![\w\d])\.\d|%\s*%',q):return result
    with closing(verified_db(db)) as c,c:
        c.execute('BEGIN')
        meta=c.execute('SELECT * FROM meta').fetchall()
        if len(meta)!=1 or meta[0][2]!=MODEL or snapshot(Path(meta[0][0]))[1]!=meta[0][1]:raise ValueError('stale or incompatible index; rebuild')
        ranked=candidates(c,tokens(q))
    result['retrieved']=[r['id'] for r in ranked[:k]]
    matches=[]
    for r in ranked:
        # Remove identifiers before parsing numbers: e.g. WMT 2014 and SQuAD 1.1.
        rest=q
        for key in ('subject','scope','metric'):
            phrase=r[key].casefold()
            pattern=r'(?<!\w)'+re.escape(phrase)+r'(?!\w)'
            if not re.search(pattern,rest):break
            rest=re.sub(pattern,' ',rest)
        else:
            if r['unit']=='polarity':
                phrases={'uses':'present','used':'present','includes':'present','did not use':'absent','does not use':'absent','omits':'absent','excludes':'absent','without':'absent'}
                words=' '.join(tokens(rest))
                for phrase,direction in sorted(phrases.items(),key=lambda item:-len(item[0])):
                    if not re.search(r'\b'+phrase+r'\b',words):continue
                    remainder=re.sub(r'\b'+phrase+r'\b','',words,count=1)
                    if set(tokens(remainder))-{'the','original','in','on','study','always','every','all','settings','across','architecture'}:break
                    broad=bool(set(tokens(remainder))&{'always','every','all'})
                    same=direction==r['value']
                    matches.append((r,'qualifies' if same and broad else ('supports' if same else 'contradicts')))
                    break
                continue
            unit=r['unit'].casefold()
            if unit=='%':
                if not re.search(r'%|\bpercent\b',rest):continue
                rest=re.sub(r'%|\bpercent\b',' ',rest)
            elif unit!='points':
                if not re.search(r'\b'+re.escape(unit)+r'\b',rest):continue
                rest=re.sub(r'\b'+re.escape(unit)+r'\b',' ',rest)
            # A bare percentage without a percent sign is ambiguous. Explicit fractions are supported separately.
            between=re.fullmatch(r'\s*(?:(?:on|the|was|is|of|reported|achieved|accuracy)\s+)*between\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)\s*[.]?\s*',rest)
            if between:
                lo,hi=map(Decimal,between.groups())
                if lo<=hi: matches.append((r,'supports' if lo<=Decimal(r['value'])<=hi else 'contradicts'))
                continue
            op='='
            # If the numerical left operand precedes the entity, invert a symbolic inequality.
            reverse=bool(re.match(r'^\s*\d+(?:\.\d+)?\s*(?:%|percent|points)?\s*(?:>=|<=|<|>)',q))
            for pattern,symbol in OPERATORS:
                if re.search(pattern,rest):
                    rest=re.sub(pattern,' ',rest,count=1);op=symbol;break
            if reverse:op={'>':'<','<':'>','>=':'<=','<=':'>='}.get(op,op)
            nums=re.findall(r'(?<!\w)\d+(?:\.\d+)?(?!\w)',rest)
            approx=bool(re.search(r'\b(?:about|approximately|roughly)\b',rest))
            if approx and op!='=':continue
            rest=re.sub(r'\b(?:about|approximately|roughly)\b',' ',rest)
            if len(nums)!=1 or re.search(r'(?<!\w)-\d',rest):continue
            residual=re.sub(r'(?<!\w)\d+(?:\.\d+)?(?!\w)',' ',rest)
            if set(tokens(residual))-STOP or re.search(r'\b(?:not|never)\b|[<>=!%]',residual):continue
            observed=Decimal(r['value']); target=Decimal(nums[0])
            if approx:observed=observed.quantize(Decimal(1).scaleb(target.as_tuple().exponent),rounding=ROUND_HALF_UP)
            valid=compare(observed,op,target)
            universal=bool(re.search(r'\b(?:all|every|always|universally)\b',residual))
            matches.append((r,'qualifies' if valid and universal else ('supports' if valid else 'contradicts')))
    if not matches:return result
    outcomes={v for _,v in matches}
    result['verdict']=next(iter(outcomes)) if len(outcomes)==1 else 'conflicting_evidence'
    result['citations']=[{'id':r['id'],'paper':r['paper'],'url':r['url'],'section':'Abstract','quote':r['quote'],'scope':r['scope']} for r,_ in matches[:k]]
    if len(outcomes)>1:
        result['citations']=[next({'id':r['id'],'paper':r['paper'],'url':r['url'],'section':'Abstract','quote':r['quote'],'scope':r['scope']} for r,v in matches if v==outcome) for outcome in sorted(outcomes)]
    result['explanation']={'qualifies':'The cited result is limited to the named setting. It does not establish the broader claim.',
        'supports':'The claim agrees with the cited observation in its stated scope.',
        'contradicts':'The claim conflicts with the cited observation in its stated scope.',
        'conflicting_evidence':'Matching sources disagree on the numerical condition.'}[result['verdict']]
    return result

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build');b.add_argument('corpus',type=Path)
    q=sub.add_parser('check');q.add_argument('claim');q.add_argument('--top-k',type=int,default=5)
    for p in (b,q):p.add_argument('--db',type=Path,default=Path('claims.sqlite'))
    a=cli.parse_args()
    try:
        if a.cmd=='build':build(a.corpus,a.db)
        else:print(json.dumps(assess(a.claim,a.db,a.top_k),ensure_ascii=False,indent=2))
    except (OSError,ValueError,sqlite3.Error) as e:
        print('Claim Finder error:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
