"""Lossless JSON/JSONL storage, and external media commands."""
import json
import subprocess
from pathlib import Path


def command(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True).stdout


def write(path, value, compact=False):
    path = Path(path)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                                    separators=(',', ':') if compact else None), encoding='utf-8')
    temp.replace(path)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def jsonl(path, rows):
    path = Path(path)
    temp = path.with_suffix('.jsonl.tmp')
    with temp.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
    temp.replace(path)
