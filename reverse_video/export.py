"""Reconcile time-based evidence and create both output formats."""
from .io import write, read, jsonl
from .reviews import text_events,load_lines
from .brief import export_brief
from .brands import collect
from .transcript import clean_word,export_transcript
from .post_context import load as load_post_context
from .core_contract import publish,validate


def overlap(a, b):
    return max(0, min(a['end'], b['end']) - max(a['start'], b['start']))


def assemble(folder, metadata, video, visual=None, text_review=None, brand_review=None):
    shots = read(folder / 'shots.json')
    words = [clean_word(w) for w in read(folder/'words.json')] if (folder/'words.json').exists() else []
    duration = metadata.get('duration')
    if duration is not None:
        for row in words + shots:
            start, end = row['start'], row['end']
            row['start'] = max(0, min(start, duration))
            row['end'] = max(row['start'], min(end, duration))
            if (start, end) != (row['start'], row['end']):
                row['raw_model_range'] = [start, end]
    compact_metadata={k:metadata[k] for k in ('duration','fps','width','height','has_audio','asr_model','source_sha256') if k in metadata}
    receipt_path=folder/'input.json'
    if receipt_path.exists():
        receipt=read(receipt_path)
        compact_metadata['workflow']=receipt.get('config',{}).get('workflow','legacy')
        compact_metadata['source_sha256']=receipt.get('config',{}).get('source_sha256',receipt.get('sha256'))
    transcript_first=compact_metadata.get('workflow')=='transcript_first_v1'
    reviewed_ids = set()
    transcript=export_transcript(folder,words)
    for word in words:
        word['shot_ids']=[s['id'] for s in shots if overlap(word,s)>0]
    visuals = []
    if visual:
        # LF only: Unicode line separators may appear within source text.
        with open(visual, encoding='utf-8') as f:
            import json
            visuals = [json.loads(line) for line in f if line.strip()]
        shot_ids = {s['id'] for s in shots}
        visual_ids=set()
        for i,row in enumerate(visuals):
            row.setdefault('id',f'visual_{i:06}')
            if row['id'] in visual_ids:
                raise ValueError('Duplicate visual ID')
            visual_ids.add(row['id'])
            if transcript_first:
                from .visual_evidence import bind
                bind(row,folder,compact_metadata['source_sha256'])
                continue
            if row.get('shot_id') not in shot_ids or not isinstance(row.get('description'), str):
                raise ValueError('Visual row needs a valid shot_id and string description')
            shot = next(s for s in shots if s['id'] == row['shot_id'])
            row.update(type='visual', start=shot['start'], end=shot['end'])
            reviewed_ids.add(row['shot_id'])
    texts = text_events(text_review, metadata.get('duration', float('inf')))
    tails = read(folder/'tail_events.json') if (folder/'tail_events.json').exists() else []
    sampling = read(folder/'sampling.json') if (folder/'sampling.json').exists() else {}
    vision_status=('reviewed_requested_samples' if visuals else 'awaiting_chat_review' if (folder/'ocr_request.json').exists() else 'not_requested') if transcript_first else (('reviewed_samples' if reviewed_ids == {s['id'] for s in shots} else 'partially_reviewed_samples') if visuals else 'awaiting_chat_review')
    master = {'schema_version': '2.2', 'source': str(video), 'metadata': compact_metadata,
              'timing': 'seconds; ranges are half-open [start,end)',
              'status': {'scene_review':('not_requested' if transcript_first else metadata.get('scene_review_status','legacy_unreviewed')),'vision': vision_status,
                         'text': 'reviewed_samples' if texts else 'awaiting_review' if (folder/'ocr_request.json').exists() or not transcript_first else 'not_requested',
                         'asr': 'not_applicable_no_audio' if transcript_first and not metadata.get('has_audio') else 'complete' if (folder / 'words.json').exists() else 'pending'},
              'shots': shots, 'words': words, 'transcript':transcript, 'visuals': visuals,
              'text_events': texts, 'tail_events': tails}
    if (folder/'ocr_request.json').exists():
        from .cache import file_digest
        req=read(folder/'ocr_request.json')
        if req['source_sha256']!=compact_metadata.get('source_sha256'):raise ValueError('OCR request source mismatch')
        coverage=read(folder/'text_coverage.json') if (folder/'text_coverage.json').exists() else {}
        if text_review and coverage.get('request_id')==req['request_id'] and coverage.get('text_review_sha256')==file_digest(text_review):
            master['text_coverage']=coverage
        else:
            master['text_coverage']={'status':'awaiting_chat_review','requested_frames':len(req['frames']),'reviewed_frames':0,'all_text_in_video_confirmed':False}
    if transcript_first:
        req=read(folder/'ocr_request.json') if (folder/'ocr_request.json').exists() else {'frames':[]}
        master['frames']=[dict(f,type='frame',start=f['time'],end=f['frame_end']) for f in req['frames']]
        master['analysis_scope']='Transcript and optional caption first; visual evidence covers requested samples only, never all video content.'
    validate(master)
    master['post_context']=load_post_context(folder,compact_metadata.get('source_sha256'))
    master['status']['caption']=master['post_context']['status']
    brands=collect(folder,master,brand_review)
    master['brand_recognition']=brands
    master['status']['brands']=brands['status']
    write(folder/'brands.json',brands)
    export_brief(folder,master)
    publish(folder,master)
    write(folder / 'master_video.json', master)
    events = sorted(shots + words + visuals + texts + tails + transcript, key=lambda r: (r['start'], r['type']))
    jsonl(folder / 'events.jsonl', events)
    jsonl(folder / 'vision_requests.jsonl', [
        {'shot_id': s['id'], 'start': s['start'], 'end': s['end'], 'frames': s.get('frames', []),
         'review_status': 'reviewed_samples' if s['id'] in reviewed_ids else 'pending', 'instruction': 'Describe visible content; transcribe visible text. Do not infer unseen motion.'}
        for s in shots])
    jsonl(folder/'text_events.jsonl',texts)
    jsonl(folder/'visual_change_requests.jsonl',sampling.get('visual_change_candidates',[]))
    return master
