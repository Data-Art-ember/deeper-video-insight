"""Extract one original image per second only inside accepted review windows."""
import math
from pathlib import Path
import cv2
from .cache import file_digest
from .io import write


def extract(video,folder,windows,sha,duration):
    if file_digest(video)!=sha:raise ValueError('Screenshot source mismatch')
    intervals=[]
    for w in sorted(windows,key=lambda w:w['start']):
        a,b=w['start'],w['end']
        if not 0<=a<b<=duration:raise ValueError('Screenshot window outside source')
        if intervals and a<=intervals[-1][1]:intervals[-1][1]=max(b,intervals[-1][1])
        else:intervals.append([a,b])
    targets_by_time={}
    for rate in {w.get('sample_fps',1) for w in windows}:
        spans=[]
        for w in sorted(windows,key=lambda w:w['start']):
            if w.get('sample_fps',1)!=rate:continue
            a,b=w['start'],w['end']
            if spans and a<=spans[-1][1]:spans[-1][1]=max(b,spans[-1][1])
            else:spans.append([a,b])
        for a,b in spans:
            for i in range(math.ceil((b-a)*rate)):
                t=round(a+i/rate,9)
                if t<b:targets_by_time[t]=max(b,targets_by_time.get(t,b))
    targets=sorted(targets_by_time.items())
    folder.mkdir(exist_ok=True);dest=folder/'requested_frames';dest.mkdir(exist_ok=True)
    frames=[];missing=[];cap=cv2.VideoCapture(str(video));index=0;j=0
    if not cap.isOpened():raise ValueError('Cannot decode requested video')
    fps=cap.get(cv2.CAP_PROP_FPS)
    try:
        while j<len(targets):
            ok,image=cap.read()
            if not ok:break
            t=max(0,cap.get(cv2.CAP_PROP_POS_MSEC)/1000)
            while j<len(targets) and t>=targets[j][1]:
                missing.append(targets[j][0]);j+=1
            if j==len(targets):break
            if t+1e-6>=targets[j][0]:
                path=dest/f'frame_{index:07}.jpg'
                if not cv2.imwrite(str(path),image,[cv2.IMWRITE_JPEG_QUALITY,95]):raise RuntimeError('Cannot save screenshot')
                h,w=image.shape[:2]
                frames.append({'id':f'ocr_frame_{index:07}','frame_index':index,'time':t,
                    'requested_time':targets[j][0],'frame_end':min(duration,t+1/fps),'path':str(path.resolve()),'preview_path':str(path.resolve()),
                    'sha256':file_digest(path),'width':w,'height':h})
                j+=1
            index+=1
    finally:cap.release()
    if targets and not frames:raise RuntimeError('No requested frames could be decoded')
    missing.extend(a for a,b in targets[j:])
    result={'unfulfilled_sample_times':missing,'requested_sample_times':[a for a,b in targets],'ocr_frames':frames,'sample_interval_seconds':1/windows[0].get('sample_fps',1) if windows and len({w.get('sample_fps',1) for w in windows})==1 else None,'requested_windows':windows,
        'merged_intervals':intervals,'source_sha256':sha,'decoded_frames':index+1,
        'decoder_passes':1,'shots':[],'visual_change_candidates':[],
        'limitations':'Requested windows only. Short overlays or animation may be missed. Preview reuses the same original image. No whole-video OCR coverage claim.'}
    write(folder/'sampling.json',result)
    from .ocr_review import request
    return request(folder,result,sha)
