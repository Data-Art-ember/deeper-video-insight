"""Source-bound chat/API handoff: review transcript, request only justified visual windows."""
import math
from .cache import digest
from .io import read,write


def prepare(folder,master):
    body={'contract_version':'transcript-review-1','source_sha256':master['metadata']['source_sha256'],
          'transcript':master['transcript'],'post_context':master['post_context'],
          'duration':master['metadata']['duration'],'has_audio':master['metadata']['has_audio'],
          'backend':'chat','api_execution_enabled':False,
          'instruction':'Read the transcript first. Analyze supported project fields with evidence IDs and seconds. Do not rewrite raw ASR or guess names. Request visual windows only for unclear speech, visual-only fields or unresolved evidence; explain each question. No request means visuals not inspected, not absent. No audio/empty transcript requires visual review or explicit uncertainty.',
          'response_format':{'request_id':'copy','source_sha256':'copy','reviewer':'name',
             'decision':'sufficient | needs_visual | uncertain','summary':'transcript analysis or uncertainty',
             'windows':[{'start':12,'end':15,'question':'What needs confirmation?', 'evidence_refs':['transcript_...']}]}}
    body['request_id']=digest(body)
    # Optional display guidance leaves existing source-bound review IDs valid.
    body['sampling_guidance']='Each window accepts optional sample_fps: 1 (default), 2 or 4.'
    write(folder/'transcript_review_request.json',body)
    return body


def accept(request,response):
    for k in ('request_id','source_sha256'):
        if response.get(k)!=request[k]:raise ValueError('Transcript review belongs to another request/source')
    if not isinstance(response.get('reviewer'),str) or not response['reviewer'].strip() or not isinstance(response.get('summary'),str) or not response['summary'].strip():
        raise ValueError('Reviewer and analysis/uncertainty summary required')
    decision=response.get('decision');windows=response.get('windows')
    if decision not in ('sufficient','needs_visual','uncertain') or not isinstance(windows,list):raise ValueError('Invalid review decision/windows')
    if (decision=='needs_visual')!=bool(windows):raise ValueError('Only needs_visual may request nonempty windows')
    if decision=='sufficient' and not request['transcript']:raise ValueError('Empty transcript cannot support a sufficient decision')
    ids={r['id']:r for r in request['transcript']}
    for w in windows:
        if not isinstance(w,dict):raise ValueError('Visual window must be an object')
        a,b=w.get('start'),w.get('end')
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (a,b)) or not 0<=a<b<=request['duration']:
            raise ValueError('Visual window must be finite and within source')
        if not isinstance(w.get('question'),str) or not w['question'].strip():raise ValueError('Each window needs a question')
        if type(w.get('sample_fps',1)) is not int or w.get('sample_fps',1) not in (1,2,4):raise ValueError('sample_fps must be 1, 2 or 4')
        refs=w.get('evidence_refs')
        if not isinstance(refs,list) or any(r not in ids for r in refs):raise ValueError('Unknown transcript evidence')
        if any(min(b,ids[r]['end'])<=max(a,ids[r]['start']) for r in refs):raise ValueError('Transcript reference does not overlap visual window')
    return dict(response,visual_policy='requested_windows',validation_note='Identity and structure checked, not semantic accuracy.')
