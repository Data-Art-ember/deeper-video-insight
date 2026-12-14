"""Validated human/chat visual and text timeline imports."""
from pathlib import Path
import json


def load_lines(path):
    if not path:
        return []
    with Path(path).open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def text_events(path, duration):
    rows=load_lines(path);seen=set()
    for i,row in enumerate(rows):
        if not isinstance(row.get('text'),str) or not 0<=row.get('start',-1)<row.get('end',-1)<=duration:
            raise ValueError('Text events require text and valid independent start/end')
        if not row.get('evidence_frames'):
            raise ValueError('Text events require evidence_frames')
        row.setdefault('id',f'text_{i:06}')
        if row['id'] in seen:
            raise ValueError('Duplicate text event ID')
        seen.add(row['id']);row['type']='text';row.setdefault('timing_status','reviewed_samples_not_frame_exact')
    return rows
