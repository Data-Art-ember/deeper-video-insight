"""Refresh analysis exports from existing checkpoints, without model calls."""
import argparse
import fcntl
from .io import read,write
from .export import assemble


def main():
    from pathlib import Path
    p=argparse.ArgumentParser(description='Re-export existing video analysis; no models run')
    p.add_argument('folder',type=Path)
    p.add_argument('--caption-md',type=Path)
    p.add_argument('--caption-video-id')
    p.add_argument('--ocr-response',type=Path)
    p.add_argument('--visual',type=Path)
    p.add_argument('--text-review',type=Path)
    p.add_argument('--brand-review',type=Path)
    a=p.parse_args();folder=a.folder.resolve(strict=True)
    with (folder/'.run.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old=read(folder/'master_video.json')
        metadata=read(folder/'metadata.json')
        metadata['scene_review_status']=old['status'].get('scene_review','legacy_unreviewed')
        if a.ocr_response:
            if a.text_review:raise ValueError('Use OCR response or legacy text review, not both')
            from .ocr_review import accept
            accept(folder,read(folder/'ocr_request.json'),read(a.ocr_response),metadata['duration'])
            a.text_review=folder/'text_review.jsonl'
        if a.caption_md:
            from .post_context import attach
            sha=old['metadata'].get('source_sha256')
            if not sha:raise ValueError('Caption context requires source-bound core')
            attach(folder,Path(old['source']),sha,a.caption_md,a.caption_video_id)
        def review(explicit,default):
            path=folder/default
            return explicit or (path if path.exists() else None)
        master=assemble(folder,metadata,old['source'],
            review(a.visual,'visual_review.jsonl'),review(a.text_review,'text_review.jsonl'),
            review(a.brand_review,'brand_review.jsonl'))
        if 'narrative' in old:
            from .agent_review import publish_review
            if master['post_context'] != old['post_context'] or master['transcript'] != old['transcript']:
                from .transcript_review import prepare
                from .agent_review import review as agent_review
                from .runtime import Runner
                narrative=agent_review(Runner(folder),Path(old['source']),prepare(folder,master),None)
                status=read(folder/'run_status.json')
                write(folder/'run_status.json',dict(status,narrative=narrative['status'],round=narrative['round'],image_count=len(narrative['images'])))
            else:
                narrative=old['narrative']
            publish_review(folder,narrative)
        write(folder/'export_status.json',{'schema_version':'2.2','models_rerun':False,'status':master['status']})
    print(folder/'llm_brief.json')


if __name__=='__main__':
    main()
