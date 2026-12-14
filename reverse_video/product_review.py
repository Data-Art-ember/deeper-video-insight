"""Independent, opt-in packaging review. Existing narrative rounds keep their IDs."""
from pathlib import Path
from . import product_frames, qa
from .io import read, write
from .cache import digest, file_digest


def options(parser):
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--deep-products',action='store_true',help='Suggest extra frames for products, variants and packaging')
    group.add_argument('--standard-only',action='store_true',help='Run only the standard review, even when resuming')
    group.add_argument('--ask-products',action='store_true',help='Ask once before processing')


def enabled(args):
    if args.ask_products:
        return input('Mặc định phân tích nội dung và nhận diện thương hiệu. Cần rà sâu thêm từng sản phẩm, phiên bản và bao bì không? [c/K] ').strip().lower() in ('c','có','y','yes')
    return args.deep_products


# Historical JPEG review IDs include this sampler's source hash and absolute image paths.
LEGACY_JPEG = '1a6a7965ae816817e49610f1bc1e456656370f7ad7c074201d772ea985dbbc0d'


def review(runner, video, base, reply, *, targets=None, scope_id=None):
    folder = runner.folder
    sha = base['source_sha256']
    survey = read(folder/'survey.json')['times']
    saved = folder/'product_request.json'
    prior_req = read(saved) if saved.exists() else {}
    legacy = (prior_req.get('base_id') == base['request_id'] and
              any(page['window'] is None and page['path'].endswith('.jpg')
                  for page in prior_req.get('images',{}).values()))
    code = LEGACY_JPEG if legacy else file_digest(product_frames.__file__)
    images, refs = {}, {}
    window = pending = None
    for number in range(1,33):
        inputs = dict(source=sha,code=code,survey=survey,window=window)
        name = 'products_'+digest(inputs)[:16]
        page = runner.run(name,folder/(name+'.json'),
                          lambda:product_frames.sheet(video,folder,name,base['duration'],survey,window,legacy=legacy),
                          inputs=inputs)
        if pending:
            prior, response = pending
            prior.parent.mkdir(parents=True, exist_ok=True)
            write(prior,response)
            pending = None
        images[name] = page
        refs.update({f'{name}_{i}':[t,t] for i,t in enumerate(page['times'])})
        req = dict(source_sha256=sha,base_id=base['request_id'],images=images.copy(),
                   evidence=refs.copy(),round=number)
        if targets:
            req.update(targets=targets,scope_id=scope_id)
        req['request_id']=digest(req)
        req['guide'] = ('Read the product sheets, qa.json, caption and transcript. Candidates are not detections. '
            'Return request_id, source_sha256, reviewer, decision. For zoom, add window with start/end '
            '(up to 2.5 seconds), optional normalized region [x,y,width,height] before mirror and mirror boolean. '
            'Otherwise use sufficient or uncertain with summary, entities and limitations. Each entity needs '
            'name, role, packaging, confidence confirmed|possible|unknown and refs from evidence. '
            'Record readable product line, variant, volume or weight in packaging. Note missing details. '
            'Exclude unrelated items. Never inventory shelves.')
        if targets:
            req['guide'] += (' Inspect only targets. Every zoom response and every entity must include '
                             'target (key such as m0) and brand copied from targets. Use the specified focus only. '
                             'Copy the target role for each entity. Do not expand to other products of the same brand.')

        path = folder/'product_rounds'/req['request_id']/'response.json'
        supplied = reply is not None and reply.get('request_id')==req['request_id']
        if path.exists():
            result = read(path)
            if supplied and reply!=result:
                raise ValueError('Conflicting product response')
        elif supplied:
            result = reply
        else:
            if reply is not None:
                raise ValueError('Stale product response')
            result = None
        status = dict(status='pending',request_id=req['request_id'],round=number,
                      sheets=len(images),samples=sum(i['samples'] for i in images.values()),tiles=len(refs))
        if result is not None:
            if supplied:
                reply = None
            if (result['source_sha256']!=sha or result['request_id']!=req['request_id']
                    or not result['reviewer'].strip()):
                raise ValueError('Wrong product response identity')
            decision = result['decision']
            if decision=='zoom':
                if targets:
                    from .mentions import check_target
                    check_target(result,targets)
                window = result['window']
                if (number==32 or not isinstance(window,dict) or
                        any(window==i['window'] for i in images.values())):
                    raise ValueError('Duplicate or invalid product window')
                # Only persist a zoom decision after extraction succeeds on the next iteration.
                pending = (path,result)
            elif decision in ('sufficient','uncertain'):
                if reply is not None or not result['summary'].strip():
                    raise ValueError('Product review closed or missing summary')
                entities = result['entities']
                qa.validate(dict(audio_role='uncertain',entities=entities,observations=[],
                                 limitations=result['limitations']),refs,None)
                if not entities and decision=='sufficient' and not result['limitations'].strip():
                    raise ValueError('Document limitations of a negative result')
                if targets:
                    from .mentions import check_target
                    for entity in entities:
                        check_target(entity,targets)
                used = {r for e in entities for r in e['refs']}
                status.update(status=decision,summary=result['summary'],entities=entities,
                              limitations=result['limitations'],evidence_seconds={k:refs[k] for k in sorted(used)})
                path.parent.mkdir(parents=True,exist_ok=True)
                write(path,result)
            else:
                raise ValueError('Unknown product review decision')
        if result is None or status['status']!='pending':
            if not legacy:
                status['image_files'] = {key:Path(page['path']).name for key,page in images.items()}
            write(folder/'product_request.json',req)
            return status
