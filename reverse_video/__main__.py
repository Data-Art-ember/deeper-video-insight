"""Transcript-first CLI; the assistant requests visual windows only when needed."""
import argparse
import fcntl
from pathlib import Path
from .transcript_flow import execute


def run_video(argv=None, loader=None):
    p=argparse.ArgumentParser(description='ASR first, chat analysis, optional screenshots at 1fps')
    p.add_argument('video',type=Path);p.add_argument('--out',type=Path,required=True)
    from .product_review import options, enabled
    options(p)
    p.add_argument('--language',default='vi')
    p.add_argument('--separation',choices=['auto','never','always'],default='never')
    p.add_argument('--caption-md',type=Path);p.add_argument('--caption-video-id')
    p.add_argument('--mention-response',type=Path)
    p.add_argument('--product-response',type=Path)
    p.add_argument('--agent-response',type=Path)
    p.add_argument('--transcript-response',type=Path)
    p.add_argument('--ocr-response',type=Path);p.add_argument('--visual',type=Path);p.add_argument('--brand-review',type=Path)
    a=p.parse_args(argv);a.asr_loader=loader;video=a.video.resolve(strict=True);folder=a.out.resolve();folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.run.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Another process owns this output folder') from None
        if a.product_response and (a.ask_products or a.standard_only):
            p.error('Product replies require deep product review')
        a.deep_products=enabled(a) or a.product_response is not None
        # Keep the user's prior selection when continuing the same analysis.
        if not a.standard_only and not a.ask_products and not a.deep_products and (folder/'run_status.json').exists():
            from .io import read
            a.deep_products=read(folder/'run_status.json').get('products','off')!='off'
        code=execute(a,video,folder)
        if argv is None and (folder.parent/'catalog.json').exists():
            from .batch import build_catalog
            build_catalog(folder.parent)
        return code


def main():
    raise SystemExit(run_video())


if __name__=='__main__':main()
