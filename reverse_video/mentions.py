"""Evidence-backed mentions define the scope of a new product review."""
from .cache import digest
from .io import read,write

GUIDE = {
    'instruction': 'On final review include mentions. Read the transcript first. Check caption and on-screen text, '
        'and use images to resolve a spoken or written reference. A package or logo alone is not a mention. '
        'Omit incidental items, including other products from the same brand. Group by brand and subject. '
        'Rate only that subject. Use null for an unsupported sentiment. Do not infer intent from mere presence. '
        'Set focus only for a product needing closer inspection in this brief. Otherwise use null. '
        'No supported mention means items=[] with a reason. Keep uncertain identities in limitations.',
    'mentions':dict(items=[dict(brand='name',role='review | comparison | example | used_together | reference | promotion',
        basis='voice | caption | overlay | contextual',subject='specific target of opinion',
        sentiment='positive | negative | neutral | null',reason='why',refs=['transcript_000000'],
        focus='specific product to inspect, or null')],limitations='uncertainties')
}

ROLES={'review','comparison','example','used_together','reference','promotion'}


def validate(value, evidence, caption):
    if not isinstance(value,dict) or set(value)!={'items','limitations'}:
        raise ValueError('Expected mention items and limitations')
    items=value['items']
    if not isinstance(items,list) or not isinstance(value['limitations'],str):
        raise ValueError('Invalid mention result')
    if not items and not value['limitations'].strip():
        raise ValueError('Explain why no mention was verified')
    seen=set()
    for m in items:
        if not isinstance(m,dict) or set(m)!=set(GUIDE['mentions']['items'][0]):
            raise ValueError('Invalid mention fields')
        for k in ('brand','subject','reason'):
            if not isinstance(m[k],str) or not m[k].strip():
                raise ValueError('Mention needs '+k)
        key=(m['brand'].strip().casefold(),m['subject'].strip().casefold())
        if key in seen:
            raise ValueError('Duplicate brand and subject')
        seen.add(key)
        if m['role'] not in ROLES or m['sentiment'] not in ('positive','negative','neutral',None):
            raise ValueError('Invalid mention role or sentiment')
        if m['focus'] is not None and (not isinstance(m['focus'],str) or not m['focus'].strip()):
            raise ValueError('Specify a product focus or null')
        refs=m['refs']
        if not isinstance(refs,list) or not refs or any(not isinstance(r,str) or
                (not caption if r=='caption' else r not in evidence) for r in refs):
            raise ValueError('Missing or unknown mention evidence')
        image=any(k.startswith(('survey_','moments_','ocr_frame_')) for k in refs)
        voice=any(k.startswith('transcript_') for k in refs)
        if not {'caption':'caption' in refs,'voice':voice,'overlay':image,
                'contextual':image and (voice or 'caption' in refs)}.get(m['basis']):
            raise ValueError('Mention basis needs corresponding evidence')
    return value


def resolve(folder,story,base,path):
    """Use a final review or add mentions to a previously closed V5 request."""
    if story['status']=='pending':
        if path: raise ValueError('Finish the content review first')
        return
    request=read(folder/'agent_request.json')
    saved=folder/'mention_rounds'/request['request_id']/'response.json'
    if not path and not saved.exists():
        return
    reply=read(path or saved)
    if (reply.get('request_id')!=request['request_id'] or reply.get('source_sha256')!=base['source_sha256']
            or not isinstance(reply.get('reviewer'),str) or not reply['reviewer'].strip()):
        raise ValueError('Wrong mention source or reviewer')
    result=validate(reply['mentions'],request['evidence'],base.get('post_context',{}).get('caption'))
    if story.get('mentions',result)!=result or (saved.exists() and read(saved)!=reply):
        raise ValueError('Conflicting mention review. Use a separate output folder.')
    if not saved.exists():
        saved.parent.mkdir(parents=True,exist_ok=True)
        write(saved,reply)
    story['mentions']=result


def products(runner,video,base,story,reply):
    from .product_review import review
    mentions=story.get('mentions')
    if mentions is None:
        # Read historical completed reviews without starting a new unscoped pass.
        prior=runner.folder/'product_request.json'
        if prior.is_file() and not reply and story['status']!='pending':
            req=read(prior)
            done=runner.folder/'product_rounds'/req['request_id']/'response.json'
            if ('targets' not in req and req['base_id']==base['request_id'] and done.is_file()
                    and read(done)['decision'] in ('sufficient','uncertain')):
                return review(runner,video,base,None)
        if reply: raise ValueError('Review mentions before requesting product photos')
        return dict(status='pending_mentions',sheets=0)
    targets={f'm{i}':dict(brand=m['brand'],focus=m['focus'],role=m['role'])
             for i,m in enumerate(mentions['items']) if m['focus'] is not None}
    if not targets:
        if reply: raise ValueError('No product selected for review')
        return dict(status='skipped',sheets=0)
    return review(runner,video,base,reply,targets=targets,scope_id=digest(mentions))


def check_target(item, targets):
    target=targets.get(item.get('target'))
    if (target is None or item.get('brand')!=target['brand']
            or item.get('role',target['role'])!=target['role']):
        raise ValueError('Product outside reviewed brand and focus')
