"""Chat/API review rounds scoped to a transcript, source and overview."""
from pathlib import Path
from .cache import digest, file_digest
from .io import read, write, jsonl
from .survey import generate
from . import qa, mentions
from .transcript_review import accept
from .screenshots import extract

ROLES = 'hook context info proof turn payoff cta mood loop'.split()


def validate_beats(beats, duration, evidence):
    if not isinstance(beats,list) or not beats:
        raise ValueError('Expected narrative beats')
    for beat in beats:
        start,end = beat['start'],beat['end']
        if not 0 <= start < end <= duration or beat['role'] not in ROLES or not beat['text'].strip():
            raise ValueError('Invalid narrative beat')
        if not beat['refs']:
            raise ValueError('Missing narrative evidence')
        for ref in beat['refs']:
            if ref not in evidence:
                raise ValueError('Unknown narrative evidence')
            a,b = evidence[ref]
            if b < start or a >= end:
                raise ValueError('Evidence outside narrative beat')


def review(runner, video, base, reply):
    folder = runner.folder
    sha = base['source_sha256']
    duration = base['duration']
    survey = generate(runner,video,sha,'survey')
    evidence = {r['id']:[r['start'],r['end']] for r in base['transcript']}
    images = {}
    history = []
    def add_sheet(name, sheet):
        images[name] = sheet
        for i,t in enumerate(sheet['times']):
            evidence[f'{name}_{i}'] = [t,t]
    add_sheet('survey',survey)
    for number in range(1,1001):
        request = dict(source_sha256=sha,transcript_request_id=base['request_id'],
                       round=number,history=history.copy(),images=images.copy(),evidence=evidence.copy(),
                       instruction='Read transcript_review_request.json, caption and survey. Cite timed refs for each beat. Separate voice, overlay and inference. Request more evidence if needed.',
                       response={'decision':'moments | needs_visual | sufficient | uncertain',
                                 'reviewer':'name','summary':'observations or question',
                                 'windows':'for needs_visual use transcript window schema with sample_fps 1,2,4',
                                 'beats':'for sufficient: [{start,end,role,text,refs}]','roles':ROLES})
        request['request_id'] = digest(request)
        # Add guidance outside the hashed contract to keep prior reviews reusable.
        request['qa_guidance'] = qa.GUIDE
        request['mention_guidance'] = mentions.GUIDE
        store = folder/'agent_rounds'/request['request_id']
        path = store/'response.json'
        supplied = reply and reply.get('request_id')==request['request_id']
        if path.exists():
            result = read(path)
            if supplied and reply!=result:
                raise ValueError('Conflicting response for completed round')
        elif supplied:
            result = reply
        else:
            if reply:
                raise ValueError('Stale or unrelated agent response')
            write(folder/'agent_request.json',request)
            return {'status':'pending','round':number,'images':images,'beats':[]}
        if supplied:
            reply = None
        if result['request_id']!=request['request_id'] or result['source_sha256']!=sha:
            raise ValueError('Review source mismatch')
        if not result['reviewer'].strip() or not result['summary'].strip():
            raise ValueError('Reviewer and summary required')
        decision = result['decision']
        store.mkdir(parents=True,exist_ok=True)
        if decision=='moments':
            if 'moments' in images:
                raise ValueError('Moments already supplied')
            add_sheet('moments',generate(runner,video,sha,'moments'))
        elif decision=='needs_visual':
            accept(base,dict(result,request_id=base['request_id']))
            sampling = store/'sampling.json'
            if not sampling.exists() or not all(
                    Path(f['path']).is_file() and file_digest(f['path'])==f['sha256'] for f in read(sampling)['ocr_frames']):
                extract(video,store,result['windows'],sha,duration)
            data = read(sampling)
            for f in data['ocr_frames']:
                images[f['id']] = {k:f[k] for k in ('path','time','sha256')}
                evidence[f['id']] = [f['time'],f['time']]
        elif decision=='sufficient':
            validate_beats(result['beats'],duration,evidence)
        elif decision!='uncertain':
            raise ValueError('Unknown review decision')
        if 'mentions' in result:
            if decision not in ('sufficient','uncertain'):
                raise ValueError('Only submit mentions after reviewing the sources')
            mentions.validate(result['mentions'],evidence,base.get('post_context',{}).get('caption'))
        if 'analysis' in result:
            qa.validate(result['analysis'], evidence, base.get('post_context',{}).get('caption'))
        write(path,result)
        history.append(dict(round=number,decision=decision,summary=result['summary']))
        if decision in ('sufficient','uncertain'):
            if reply:
                raise ValueError('Review already closed')
            write(folder/'agent_request.json',dict(request,closed=True))
            return dict(status=decision,round=number,images=images,summary=result['summary'],
                        **({'mentions':result['mentions']} if 'mentions' in result else {}),
                        **({'analysis':result['analysis']} if 'analysis' in result else {}),
                        beats=result['beats'] if decision=='sufficient' else [])
    raise ValueError('Review round limit reached')


def publish_review(folder, narrative):
    from .core_contract import publish
    from .brief import export_brief
    master = read(folder/'master_video.json')
    master['narrative'] = narrative
    master['status']['narrative'] = narrative['status']
    master['analysis_scope'] = 'Transcript, optional caption and sampled visual evidence. Narrative refs point to agent_request.json.'
    publish(folder, master)
    export_brief(folder, master)
    write(folder/'master_video.json', master)
    qa.export(folder,master)
    jsonl(folder/'narrative.jsonl',narrative['beats'])
