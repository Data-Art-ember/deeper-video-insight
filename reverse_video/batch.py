"""Sequential multi-video ingestion and a small analysis catalog."""
import argparse
import hashlib
import traceback
from .batch_asr import BatchASR
from . import qa
from .__main__ import run_video
from pathlib import Path
from .io import read,write,jsonl


def build_catalog(root):
    rows=[]
    stories=[]
    qa_rows=[]
    for folder in sorted(root.iterdir()):
        master_path=folder/'master_video.json'
        if (not folder.is_dir() or not master_path.exists()
                or not (folder/'llm_brief.json').exists() or not (folder/'brands.json').exists()):
            continue
        state=folder/'run_status.json'
        if state.exists() and read(state).get('local_analysis')!='complete':continue
        master=read(master_path)
        if master.get('schema_version')!='2.2':continue
        manifest=read(folder/'core_manifest.json') if (folder/'core_manifest.json').exists() else {}
        if 'narrative' in master:
            narrative=master['narrative']
            qa_rows.append(qa.export(folder,master))
            stories.append(dict(video_id=Path(master['source']).stem,run_id=folder.name,
                                status=narrative['status'],summary=narrative.get('summary'),
                                beats=narrative['beats'],evidence=str(folder.name+'/agent_request.json')))
        rows.append({'video_id':manifest.get('video_id',master['metadata'].get('source_sha256') or folder.name),'run_id':folder.name,'source':master['source'],
            'source_sha256':master['metadata'].get('source_sha256'),
            'duration':master['metadata'].get('duration'),'status':master['status'],
            'mentions':'reviewed' if 'mentions' in master.get('narrative',{}) else 'unreviewed',
            'products':master.get('narrative',{}).get('products',{}).get('status','off'),
            'narrative':master.get('narrative',{}).get('status'),
            'agent_review':read(state).get('agent_review') if state.exists() else None,
            'transcript_review_request':str((folder/'transcript_review_request.json').relative_to(root)) if (folder/'transcript_review_request.json').exists() else None,
            'llm_brief':str((folder/'llm_brief.json').relative_to(root)),
            'brands':str((folder/'brands.json').relative_to(root)),
            'post_context':master.get('post_context',{'status':'not_provided'}),
            'master':str(master_path.relative_to(root))})
    qa.publish(root,qa_rows)
    if stories:
        jsonl(root/'narratives.jsonl',stories)
    write(root/'catalog.json',{'videos':rows,'instruction':
        'Start with QA.jsonl. A null analysis is unreviewed. Check run/agent_request.json for images and run/words.json for exact times; cite video_id plus source evidence IDs and times. Pending OCR/brand review means unknown, not absent. Read post_context when provided; caption is posting context, separate from audio/OCR evidence. Missing caption never prevents analysis.'})
    return rows


def main():
    p=argparse.ArgumentParser(description='Run a local video folder sequentially')
    p.add_argument('input_dir',type=Path);p.add_argument('--out',type=Path,required=True)
    from .product_review import options, enabled
    options(p)
    p.add_argument('--language',default='vi')
    p.add_argument('--caption-md',type=Path,help='Optional shared QC Markdown; match each video by file or post ID')
    p.add_argument('--separation',choices=['auto','never','always'],default='never')
    a=p.parse_args();source=a.input_dir.resolve(strict=True);root=a.out.resolve()
    a.deep_products=enabled(a)
    if not source.is_dir():raise ValueError('Input must be a folder')
    videos=sorted(f for f in source.iterdir() if f.is_file() and f.suffix.lower() in ('.mp4','.mov','.mkv','.webm','.m4v'))
    if not videos:raise ValueError('No videos in the input folder')
    root.mkdir(parents=True,exist_ok=True);outcomes=[{'source':v.name,'status':'queued','exit_code':None} for v in videos]
    def publish(done=False):write(root/'batch_status.json',{'videos':outcomes,'complete':done})
    publish()
    # Keep separation jobs isolated so the separator never competes with resident ASR.
    loader = BatchASR() if a.separation == 'never' else None
    try:
        process_videos(outcomes, videos, a, root, publish, loader)
    finally:
        if loader:
            loader.close()
    if any(r['exit_code'] not in (0,2) for r in outcomes):raise SystemExit(1)
    if any(r['exit_code']==2 for r in outcomes):raise SystemExit(2)
    print(root/'catalog.json')


def process_videos(outcomes, videos, a, root, publish, loader):
    for row,video in zip(outcomes,videos):
        digest=hashlib.sha256()
        with video.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
        video_id=video.stem+'_'+digest.hexdigest()[:12]
        cmd=[str(video),'--out',str(root/video_id),
             '--language',a.language,'--separation',a.separation]
        if a.deep_products:cmd.append('--deep-products')
        elif getattr(a,'ask_products',False) or getattr(a,'standard_only',False):cmd.append('--standard-only')
        if a.caption_md:cmd.extend(['--caption-md',str(a.caption_md.resolve())])
        row.update(video_id=video_id,status='running');publish()
        try:
            code = run_video(cmd, loader)
        except KeyboardInterrupt:
            row.update(status='interrupted', exit_code=130)
            publish()
            raise
        except Exception:
            traceback.print_exc()
            code = 1
        row.update(exit_code=code,status='awaiting_agent_review' if code==2 else 'failed' if code else 'complete')
        publish(row is outcomes[-1])
        build_catalog(root)


if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Đã dừng. Chạy lại cùng lệnh để dùng tiếp kết quả đã lưu.')
        raise SystemExit(130) from None
