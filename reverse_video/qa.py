"""Compact, source-bound Q&A views. No model imports or media decoding."""
import json
from pathlib import Path
from .io import read, write, jsonl

GUIDE = {
    'instruction':'On final review provide analysis. Separate reported claims from observations. '
        'Always check brands across voice, caption, overlay and visible imagery, even without deep product review. '
        'Only include brands being discussed. Put brand roles and sentiment in mentions. If none can be verified, explain in limitations. '
        'Use caption, transcript or image IDs as refs. Keep unknown identities uncertain. '
        'Exclude background items. Distinguish examples and comparisons from promotion. '
        'Record readable packaging, visual text and conflicts without rewriting ASR.',
    'analysis':dict(audio_role='relevant | unrelated | mixed | no_transcript | uncertain',
        entities=[dict(name='observed name',role='role in this video',packaging='if visible',
                       confidence='confirmed | possible | unknown',refs=['survey_0'])],
        observations=[dict(kind='overlay | visual | interpretation',text='observation',refs=['survey_0'])],
        limitations='what could not be established')
}


def validate(analysis, evidence, caption):
    if not isinstance(analysis,dict) or analysis.get('audio_role') not in (
            'relevant','unrelated','mixed','no_transcript','uncertain'):
        raise ValueError('Specify audio relevance')
    if not isinstance(analysis.get('limitations',''),str):
        raise ValueError('Limitations must be text')
    def present(s):
        return isinstance(s,str) and s.strip()
    for field in ('entities','observations'):
        if not isinstance(analysis.get(field),list):
            raise ValueError('Expected list of '+field)
        for item in analysis[field]:
            if not isinstance(item,dict):raise ValueError('Expected a review item')
            refs=item.get('refs')
            if not isinstance(refs,list) or not refs or any(
                not present(k) or (not caption if k=='caption' else k not in evidence) for k in refs):
                raise ValueError('Missing or invalid Q&A evidence')
            if field=='entities':
                if item.get('packaging') is not None and not isinstance(item['packaging'],str):
                    raise ValueError('Packaging must be text or null')
                if (not present(item.get('name')) or not present(item.get('role')) or
                        item.get('confidence') not in ('confirmed','possible','unknown')):
                    raise ValueError('Entity needs name, role and confidence')
            else:
                kind=item.get('kind')
                if kind not in ('overlay','visual','interpretation') or not present(item.get('text')):
                    raise ValueError('Invalid observation')
                if kind!='interpretation' and not any(k.startswith(('survey_','moments_','ocr_frame_')) for k in refs):
                    raise ValueError('Image observation requires visual source')


def export(folder, master):
    post=master.get('post_context',{})
    story=master.get('narrative',{})
    sha=master['metadata'].get('source_sha256')
    request_path=folder/'agent_request.json'
    request=read(request_path) if request_path.exists() else {}
    refs=request.get('evidence',{})
    analysis=story.get('analysis')
    side=folder/'analysis_review.json'
    if request and request['source_sha256']!=sha:
        raise ValueError('Mismatched source')
    if side.exists() and analysis is None and request.get('closed'):
        saved=read(side)
        if (saved['source_sha256']==sha and saved['request_id']==request['request_id']
                and saved.get('reviewer')):
            analysis=saved['analysis']
    caption=post.get('caption')
    used={k for beat in story.get('beats',[]) for k in beat['refs']}
    if analysis is not None:
        validate(analysis,refs,caption)
        for x in analysis['entities']+analysis['observations']:
            used.update(x['refs'])
    text=[{k:t[k] for k in ('id','start','end','text')} for t in master.get('transcript',[])]
    row=dict(video_id=post.get('post_id') or Path(master['source']).stem,run=folder.name,
             source_sha256=sha,url=post.get('url'),caption=caption,transcript=text,
             review=story.get('status','pending'),summary=story.get('summary'),
             beats=story.get('beats',[]),analysis=analysis,
             evidence_seconds={k:refs[k] for k in sorted(used) if k!='caption'},
             sources=dict(words='words.json',images='agent_request.json',full='master_video.json'))
    if 'mentions' in story:
        row['mentions']=story['mentions']
        for item in story['mentions']['items']:
            for k in item['refs']:
                if k!='caption':row['evidence_seconds'][k]=refs[k]
    if 'products' in story:
        row['products']=story['products']
        if story['products'].get('sheets'): row['sources']['products']='product_request.json'
    path=folder/'qa.json'
    if not path.exists() or path.read_text()!=json.dumps(row,ensure_ascii=False,separators=(',',':')):
        write(path,row,compact=True)
    return row


def publish(root, rows):
    from .qa_markdown import publish as markdown
    jsonl(root/'QA.jsonl',rows)
    markdown(root,rows)


def index(root):
    rows=[]
    for folder in sorted(root.iterdir()):
        status=folder/'run_status.json'
        if not status.exists() or read(status).get('local_analysis')!='complete':
            continue
        master=read(folder/'master_video.json')
        if 'narrative' in master:
            rows.append(export(folder,master))
    publish(root,rows)
    return rows


if __name__=='__main__':
    import sys
    root=Path(sys.argv[1])
    print(len(index(root)),root/'QA.jsonl')
