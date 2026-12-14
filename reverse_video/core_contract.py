"""Source-bound evidence validation and reusable core revision."""
import math
from .cache import digest
from jsonschema import Draft202012Validator
from .paths import ROOT
from .io import read
from .io import write


def validate(master):
    ids=set();duration=master['metadata'].get('duration',float('inf'))
    sha=master['metadata'].get('source_sha256')
    for key in ('shots','words','visuals','text_events','transcript','frames'):
        for r in master.get(key,[]):
            if r['id'] in ids:raise ValueError('Duplicate evidence ID')
            ids.add(r['id'])
            if not (math.isfinite(r['start']) and math.isfinite(r['end']) and 0<=r['start']<=r['end']<=duration):
                raise ValueError('Invalid evidence time')
            if r.get('source_sha256') and r['source_sha256']!=sha:
                raise ValueError('Review source SHA mismatch')
    return ids


def publish(folder,master):
    ids=validate(master)
    payload={k:master.get(k) for k in ('shots','words','visuals','text_events','transcript','post_context','frames')}
    sha=master['metadata'].get('source_sha256')
    if 'narrative' in master:
        payload['narrative']=master['narrative']
        ids.update(master['narrative'].get('products',{}).get('evidence_seconds',{}))
        for item in master['narrative'].get('mentions',{}).get('items',[]):
            ids.update(r for r in item['refs'] if r!='caption')
        for beat in master['narrative']['beats']:
            ids.update(beat['refs'])
    revision=digest({'source':sha,'evidence':payload,'text_coverage':master.get('text_coverage')})
    manifest={'contract_version':'core-1','video_id':sha or str(master['source']),
              'source_sha256':sha,'core_revision':revision,'coverage':dict(master['status']),
              'evidence_ids':sorted(ids),'semantic_backend':'chat_review_import',
              'api_execution_enabled':False}
    if 'mentions' in master.get('narrative',{}):
        manifest['coverage']['mentions']='reviewed'
    context=master.get('post_context',{})
    if context.get('id'):
        manifest['evidence_ids'].append(context['id'])
        manifest['evidence_ids'].sort()
    if 'text_coverage' in master:
        c=master['text_coverage']
        manifest['coverage']['text_sampling']={k:c[k] for k in ('reviewed_frames','requested_frames','all_text_in_video_confirmed') if k in c}
    Draft202012Validator(read(ROOT/'contracts/core.schema.json')).validate(manifest)
    write(folder/'core_manifest.json',manifest)
    return manifest
