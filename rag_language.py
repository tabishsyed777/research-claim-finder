"""Shared phrase translation. Preserve unrecognized text and all negations."""
import json
from pathlib import Path
import re

_words=json.loads((Path(__file__).parent/'data/glossary.json').read_text())
_pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(x) for x in sorted(_words,key=len,reverse=True))+r')(?!\w)')
def translate(text):
    return _pattern.sub(lambda m:' '+_words[m.group()]+' ',text)
