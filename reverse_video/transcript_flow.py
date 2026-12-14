"""Transcript-first orchestration; visual extraction only after a source-bound chat review."""
import time
from . import media
from .audio_flow import process
from .cache import file_digest
from .export import assemble
from .io import read,write,jsonl
from .post_context import attach
from .runtime import Runner
from .transcript_review import prepare,accept


def execute(a,video,folder):
    start=time.perf_counter();sha=file_digest(video);identity=folder/'input.json'
    if identity.exists():
        old=read(identity)['config']
        if old['source_sha256']!=sha or old.get('workflow')!='transcript_first_v1':
            raise ValueError('Use a new output folder for a different source or legacy workflow')
    write(identity,{'config':{'schema_version':'2.2','source_sha256':sha,'workflow':'transcript_first_v1',
                             'language':a.language,'separation':a.separation}})
    runner=Runner(folder, getattr(a, 'asr_loader', None))
    try:
        meta=runner.run('probe',folder/'metadata.json',lambda:media.probe(video,include_frames=False),inputs={'source_sha256':sha,'include_frames':False})
        meta.update(asr_model='CohereLabs/cohere-transcribe-2.0',workflow='transcript_first_v1',scene_review_status='not_requested')
        if meta['has_audio']:process(video,folder,a.language,a.separation,runner)
        else:write(folder/'words.json',[])
        write(folder/'shots.json',[])
        attach(folder,video,sha,a.caption_md,a.caption_video_id)
        master=assemble(folder,meta,video)
        request=prepare(folder,master)
        response=read(a.transcript_response) if a.transcript_response else None
        saved=folder/'transcript_review_response.json'
        if response is None and saved.exists() and read(saved).get('request_id')==request['request_id']:response=read(saved)
        state='awaiting_transcript_review'
        if response:
            result=accept(request,response);write(saved,result);state='transcript_reviewed'
            if result['decision']=='needs_visual':
                from .screenshots import extract
                from .ocr_review import accept as accept_ocr
                req=extract(video,folder,result['windows'],sha,meta['duration']);state='awaiting_visual_review'
                ocr=read(a.ocr_response) if a.ocr_response else None
                stored=folder/'ocr_response.json'
                if ocr is None and stored.exists() and read(stored).get('request_id')==req['request_id']:ocr=read(stored)
                if ocr:
                    accept_ocr(folder,req,ocr,meta['duration']);state='reviewed_requested_samples'
                visual=a.visual
                saved_visual=folder/'visual_review.jsonl'
                if visual is None and saved_visual.exists():
                    from .reviews import load_lines
                    if all(v.get('request_id')==req['request_id'] for v in load_lines(saved_visual)):visual=saved_visual
                master=assemble(folder,meta,video,visual=visual,text_review=folder/'text_review.jsonl' if ocr else None,brand_review=a.brand_review)
                if visual:jsonl(saved_visual,[dict(v,request_id=req['request_id']) for v in master['visuals']])
            else:
                if (folder/'ocr_request.json').exists():raise ValueError('Visual evidence exists; keep its review plan or choose a fresh run')
                master=assemble(folder,meta,video,brand_review=a.brand_review)
        elif a.ocr_response or a.visual or a.brand_review:raise ValueError('Review transcript before importing further evidence')
        from .agent_review import review, publish_review
        agent_file = getattr(a,'agent_response',None)
        narrative = review(runner,video,request,read(agent_file) if agent_file else None)
        from . import mentions
        mentions.resolve(folder,narrative,request,getattr(a,'mention_response',None))
        products = {}
        if getattr(a,'deep_products',False):
            response_path = getattr(a,'product_response',None)
            products = mentions.products(runner,video,request,narrative,read(response_path) if response_path else None)
            narrative['products'] = products
        publish_review(folder,narrative)
        if meta['has_audio'] and a.separation == 'never':
            from .audio_checkpoint import retire
            retire(folder, video, a.language)
        if narrative['status']!='pending':
            state='narrative_reviewed'
        write(folder/'run_status.json',{'narrative':narrative['status'],'round':narrative['round'],
          'mentions':'reviewed' if 'mentions' in narrative else 'unreviewed',
          'products':products.get('status','off'),
          'image_count':len(narrative['images'])+products.get('sheets',0),'local_analysis':'complete','workflow':'transcript_first_v1',
          'agent_review':state,'analysis_decision':response.get('decision') if response else None,'visual_evidence_requested':bool(response and response.get('windows')),
          'elapsed_this_invocation_seconds':time.perf_counter()-start,'model_stage_seconds':runner.timings})
    except Exception as exc:
        write(folder/'run_status.json',{'local_analysis':'failed','error':str(exc)});raise
    print(folder/'TRANSCRIPT.md');print(folder/'transcript_review_request.json')
    return 0
