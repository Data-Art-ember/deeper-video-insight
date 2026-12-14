"""DVI optional image sampling. Scores are visual cues only, never label predictions."""
import math
import cv2 as cv
import numpy as np
from .cache import file_digest


def samples(video, start, end):
    cap = cv.VideoCapture(str(video))
    try:
        if start:
            cap.set(cv.CAP_PROP_POS_MSEC, max(start-.2, 0)*1000)
        target = start
        while cap.grab():
            t = cap.get(cv.CAP_PROP_POS_MSEC)/1000
            if t >= end or target >= end:
                break
            if t+1e-6 < target:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError('Unreadable product frame')
            yield t, frame
            target = start + (math.floor((t-start+1e-6)*8)+1)/8
    finally:
        cap.release()


def candidates(video, duration, survey):
    # Keep a sharp, visually distinct candidate per time bin. No disk dump of frames.
    buckets = {}
    previous = None
    bins = min(24, max(1, math.ceil(duration/3)))
    seen = 0
    for t, frame in samples(video, 0, duration):
        seen += 1
        gray = cv.cvtColor(cv.resize(frame,(144,216),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
        edges = cv.convertScaleAbs(cv.Laplacian(gray, cv.CV_16S))
        detail = np.mean(edges[20:-20].clip(max=55))
        novelty = 0 if previous is None else min(60,cv.absdiff(gray,previous).mean())
        previous = gray
        score = detail*(1+novelty/100)
        if any(abs(t-s)<.14 for s in survey):
            score *= .65
        k = min(bins-1, int(t*bins/duration))
        if k not in buckets or score > buckets[k][0]:
            buckets[k] = score,t,thumb(frame,256)
    return seen, [(t,tile) for _,t,tile in buckets.values()]


def thumb(frame, width):
    h,w = frame.shape[:2]
    scale = min(width/w, 460/h, 1)
    return cv.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv.INTER_AREA)


def detail(video, duration, window):
    a,b = window['start'],window['end']
    x,y,w,h = window.get('region',[0,0,1,1])
    flip = window.get('mirror',False)
    if not (0 <= a < b <= duration and b-a <= 2.5 and
            0 <= x < x+w <= 1 and 0 <= y < y+h <= 1 and isinstance(flip,bool)):
        raise ValueError('Expected a window up to 2.5s and a normalized region x,y,width,height')
    tiles = []
    for t,frame in samples(video,a,b):
        height,width = frame.shape[:2]
        crop = frame[int(y*height):int((y+h)*height),int(x*width):int((x+w)*width)]
        if not crop.size:
            raise ValueError('Empty product crop')
        tiles.append((t,thumb(cv.flip(crop,1) if flip else crop,420)))
    return len(tiles),tiles


def sheet(video, folder, name, duration, survey, window, *, legacy=False):
    seen,tiles = (detail(video,duration,window) if window is not None
                  else candidates(video,duration,survey))
    if not tiles:
        raise ValueError('No readable samples for product review')
    cols = min(len(tiles), 4 if window is not None else 6)
    h = max(tile.shape[0] for t,tile in tiles)+24
    w = max(tile.shape[1] for t,tile in tiles)
    out = np.zeros((math.ceil(len(tiles)/cols)*h,cols*w,3),dtype=np.uint8)
    for i,(t,tile) in enumerate(tiles):
        y,x = (i//cols)*h,(i%cols)*w
        out[y+24:y+24+tile.shape[0],x:x+tile.shape[1]] = tile
        cv.putText(out,f'{i}   {t:.3f}s',(x+3,y+17),0,.47,(255,255,255),1,cv.LINE_AA)
    preview = window is None and not legacy
    extension, options = (('.webp',[cv.IMWRITE_WEBP_QUALITY,80]) if preview
                          else ('.jpg',[cv.IMWRITE_JPEG_QUALITY,94]))
    path = folder/(name+extension)
    if not cv.imwrite(str(path),out,options):
        raise OSError(path)
    return dict(path=str(path.resolve()),sha256=file_digest(path),samples=seen,
                columns=cols,times=[round(t,6) for t,_ in tiles],window=window)
