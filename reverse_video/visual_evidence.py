"""Bind visual descriptions to actual requested screenshots, without fabricated shot spans."""
from .io import read
from .cache import file_digest


def bind(row,folder,sha):
    req=read(folder/'ocr_request.json')
    if row.get('source_sha256')!=sha or req['source_sha256']!=sha:raise ValueError('Visual source mismatch')
    if row.get('request_id',req['request_id'])!=req['request_id']:raise ValueError('Visual review belongs to another screenshot request')
    refs=row.get('frame_ids');lookup={f['id']:f for f in req['frames']}
    if not isinstance(refs,list) or not refs or any(r not in lookup for r in refs):raise ValueError('Visual needs real requested frame IDs')
    if not isinstance(row.get('description'),str) or not row['description'].strip():raise ValueError('Visual description required')
    frames=[lookup[r] for r in refs]
    if any(file_digest(f['path'])!=f['sha256'] for f in frames):raise ValueError('Visual evidence changed')
    row.update(type='visual',start=min(f['time'] for f in frames),end=max(f['frame_end'] for f in frames),
               evidence_scope='Observed requested screenshots only; intervening motion unverified')
