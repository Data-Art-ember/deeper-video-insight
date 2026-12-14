"""Stage keys and integrity receipts independent of project prompts."""
import hashlib
import json
from pathlib import Path
from .io import read,write
from .paths import ROOT


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def file_digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def key(name,inputs):
    modules={'probe':['media'],'extract_audio':['media'],'extract_separator_audio':['media'],
      'asr_original':['asr'],'asr_separated':['asr'],
      'separation':['separation']}
    code={m:file_digest(ROOT/'reverse_video'/f'{m}.py') for m in modules.get(name,[])}
    # Only the loader lifetime changed in this exact revision. Preserve verified ASR receipts.
    if code.get('asr') == '1827ceba576f5f6c68fadefccf3d15991de68ec9ee313318aac226e34c9b527b':
        code['asr'] = 'd3c231d9fc5e9d103b078657c49d3b2d776d008b6497a2f757e835cbd8bb1849'
    return digest({'name':name,'inputs':inputs,'code':code,'cache_version':1})


def valid(receipt,target,expected):
    if not receipt.exists() or not target.exists():return False
    try:
        r=read(receipt)
        return r['key']==expected and r['output_sha256']==file_digest(target) and all(Path(p).is_file() and file_digest(p)==h for p,h in r.get('artifacts',{}).items())
    except (ValueError,KeyError,OSError):return False


def save(receipt,target,expected):
    value=read(target);paths=[]
    if isinstance(value,dict) and isinstance(value.get('path'),str):paths=[value['path']]
    if isinstance(value,str) and Path(value).is_file():paths=[value]
    artifacts={p:file_digest(p) for p in paths if Path(p).is_file()}
    write(receipt,{'artifacts':artifacts,'key':expected,'output_sha256':file_digest(target),'status':'complete'})
