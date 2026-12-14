"""Prepare and resume project-specific work over reviewed videos."""
import argparse
import json
from pathlib import Path
import subprocess

from jsonschema import ValidationError
from .io import read, write, jsonl
from .project_contract import prepare, accept


def collect(root, schema, prompt, out, responses=None, worker=None):
    out.mkdir(parents=True, exist_ok=True)
    replies, errors, rows, waiting = {}, [], [], []
    if responses:
        with responses.open(encoding='utf8') as stream:
            for i, line in enumerate(stream, 1):
                try:
                    reply=json.loads(line)
                    key=reply['request_id']
                    if key in replies: raise ValueError('Duplicate request ID')
                    replies[key]=reply
                except (ValueError, TypeError, KeyError) as e:
                    errors.append(dict(line=i,error=str(e)))
    for path in sorted(root.glob('*/core_manifest.json')):
        folder=path.parent
        dest=out/folder.name
        try:
            qa=read(folder/'qa.json')
            if ('mentions' not in qa or qa['review']=='pending' or
                    qa.get('products',{}).get('status') in ('pending_mentions','pending')):
                waiting.append(dict(run=folder.name,stage='review'))
                continue
            req=prepare(folder,schema,prompt,dest,reviewed=qa)
            story=req['brief']['narrative']
            if (req['source_sha256']!=qa['source_sha256'] or story['mentions']!=qa['mentions']
                    or story.get('products')!=qa.get('products')):
                raise ValueError('Refresh video exports before processing')
            key=req['request_id']
            saved=dest/(key+'.result.json')
            reply=replies.pop(key,None)
            if saved.exists():
                validated=accept(req,read(saved))
                if reply is not None:
                    try:
                        if accept(req,reply)!=validated: raise ValueError('Conflicting result. Use a separate output directory.')
                    except (ValueError,ValidationError,KeyError,TypeError,AttributeError) as exc:
                        errors.append(dict(run=folder.name,error=str(exc)[:350]))
            else:
                if reply is None and worker:
                    proc=subprocess.run(worker,input=json.dumps(req,ensure_ascii=False),text=True,
                                        capture_output=True,timeout=600,check=True)
                    reply=json.loads(proc.stdout)
                if reply is None:
                    waiting.append(dict(run=folder.name,stage='project',request_id=key))
                    continue
                validated=accept(req,reply)
                write(saved,validated)
            rows.append(dict(validated,status='validated_project_result',source_sha256=req['source_sha256'],post_id=qa['video_id'],
                             run=folder.name,mentions=story['mentions'],summary=story['summary'],
                             evidence_seconds={**qa['evidence_seconds'],**qa.get('products',{}).get('evidence_seconds',{})}))
        except (ValueError,ValidationError,KeyError,AttributeError,TypeError,OSError,subprocess.SubprocessError) as exc:
            errors.append(dict(run=folder.name,error=str(exc)[:350]))
    errors.extend(dict(request_id=k,error='Unknown or obsolete request') for k in replies)
    jsonl(out/'project_results.jsonl',rows)
    status=dict(completed=len(rows),waiting=waiting,errors=errors)
    write(out/'status.json',status)
    return status


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('root','schema','prompt','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--responses',type=Path)
    source.add_argument('--worker',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    result=collect(**vars(args))
    print(args.out/'status.json',result['completed'],'completed',len(result['waiting']),'waiting')
    if result['errors']: raise SystemExit(1)
