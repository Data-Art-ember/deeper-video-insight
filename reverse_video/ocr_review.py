"""Chat/API-neutral OCR observations, source crops and coverage; no automatic OCR engine."""
import argparse
import fcntl
import math
from pathlib import Path
from .cache import digest,file_digest
from .io import read,write,jsonl
from .text_tracking import track
from .ocr_evidence import crop


def request(folder,sampling,sha):
    frames={f['id']:f for f in sampling['ocr_frames']}
    if (folder/'ocr_extra_frames.json').exists():
        extra=read(folder/'ocr_extra_frames.json')
        if extra['source_sha256']!=sha:raise ValueError('Extra OCR frames source mismatch')
        frames.update({f['id']:f for f in extra['frames']})
    frames=sorted(frames.values(),key=lambda f:f['frame_index'])
    body={'contract_version':'ocr-chat-1','source_sha256':sha,'frames':frames,
          'instruction':'Inspect full-frame previews and original-resolution crops. Return witnessed text with normalized bbox, raw spelling, frame_id, checked_regions, unreadable_regions. No ingredient/claim inference here.',
          'response_format':{'request_id':'copy request_id','source_sha256':'copy source_sha256','reviewer':'name','observations':[{'frame_id':'ocr_frame_0000000','checked_regions':[[0,0,1,1]],'unreadable_regions':[],'items':[{'text':'verbatim text','bbox':[0.1,0.1,0.9,0.2]}]}]},
          'backend':'chat','api_execution_enabled':False,'sample_interval_seconds':sampling['sample_interval_seconds']}
    if 'requested_sample_times' in sampling:
        body['requested_windows']=sampling['requested_windows']
        body['unfulfilled_sample_times']=sampling['unfulfilled_sample_times']
    body['request_id']=digest(body)
    write(folder/'ocr_request.json',body)
    return body


def box(value):
    if not isinstance(value,list) or len(value)!=4 or any(type(x) not in (float,int) or not math.isfinite(x) for x in value):
        raise ValueError('bbox must contain four finite numbers')
    if not 0<=value[0]<value[2]<=1 or not 0<=value[1]<value[3]<=1:raise ValueError('bbox outside normalized image')


def accept(folder,req,response,duration):
    for k in ('request_id','source_sha256'):
        if response.get(k)!=req[k]:raise ValueError('OCR response belongs to another request/source')
    if not response.get('reviewer'):raise ValueError('OCR reviewer required')
    lookup={f['id']:f for f in req['frames']};seen=set()
    observations=response.get('observations')
    if not isinstance(observations,list):raise ValueError('OCR observations must be a list')
    for o in observations:
        fid=o['frame_id']
        if fid not in lookup or fid in seen:raise ValueError('Unknown or repeated OCR frame')
        seen.add(fid);f=lookup[fid]
        if file_digest(f['path'])!=f['sha256']:raise ValueError('OCR evidence changed')
        for region in o.get('checked_regions',[]):box(region)
        for region in o.get('unreadable_regions',[]):box(region)
        for item in o['items']:
            box(item['bbox'])
            if not isinstance(item.get('text'),str) or not item['text'].strip():raise ValueError('Empty OCR text')
            if not any(r[0]<=item['bbox'][0] and r[1]<=item['bbox'][1] and r[2]>=item['bbox'][2] and r[3]>=item['bbox'][3] for r in o.get('checked_regions',[])):
                raise ValueError('Text bbox must be inside a checked region')
    events=track(observations,req['frames'],duration)
    for t in events:t.update(source_sha256=req['source_sha256'],reviewer=response['reviewer'])
    coverage={'review_scope':response.get('review_scope','Reviewer-specified regions only'),'request_id':req['request_id'],'source_sha256':req['source_sha256'],'status':'reviewed_samples' if seen else 'awaiting_chat_review','reviewed_frames':len(seen),
      'requested_frames':len(lookup),'unreviewed_frame_ids':sorted(set(lookup)-seen),
      'unreadable_regions_count':sum(len(o.get('unreadable_regions',[])) for o in observations),
      'full_frame_reviews':sum([0,0,1,1] in o.get('checked_regions',[]) for o in observations),
      'all_text_in_video_confirmed':False,'note':'Region/sample coverage, not exhaustive OCR. Track intervals do not prove continuous visibility.'}
    jsonl(folder/'text_review.jsonl',events)
    coverage['text_review_sha256']=file_digest(folder/'text_review.jsonl')
    write(folder/'ocr_response.json',response);write(folder/'text_coverage.json',coverage)
    return events,coverage


def main():
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--response',type=Path)
    p.add_argument('--crop-frame');p.add_argument('--bbox',type=float,nargs=4)
    a=p.parse_args();folder=a.folder.resolve()
    with (folder/'.run.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        req=read(folder/'ocr_request.json')
        if a.crop_frame:
            if a.bbox is None:raise ValueError('Crop requires bbox')
            print(crop(folder,a.crop_frame,a.bbox))
        elif a.response:
            accept(folder,req,read(a.response),read(folder/'metadata.json')['duration']);print(folder/'text_review.jsonl')
        else:print(folder/'ocr_request.json')


if __name__=='__main__':main()
