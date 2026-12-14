"""Bounded visual overview and optional close looks at abrupt changes."""
import cv2
import numpy as np
from .cache import file_digest


def overview(video, folder, moments=False):
    cap = cv2.VideoCapture(str(video))
    samples = []
    previous = None
    target = 0
    try:
        while cap.grab():
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if t < target:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError('Cannot read frame')
            target = t - t % .25 + .25
            gray = cv2.cvtColor(cv2.resize(frame, (54,96)), cv2.COLOR_BGR2GRAY)
            change = 0 if previous is None else float(cv2.absdiff(gray, previous).mean())
            previous = gray
            samples.append((t, change))
    finally:
        cap.release()
    if not samples:
        raise ValueError('Video has no readable frames')
    count = len(samples)
    if moments:
        centers = []
        for i in sorted(range(1,count-2), key=lambda i:samples[i+1][1]-samples[i][1]):
            if all(abs(samples[i][0]-samples[j][0]) >= 5 for j in centers):
                centers.append(i)
            if len(centers) == 5:
                break
        indices = [i+j for i in sorted(centers) for j in (-1,0,1,2)] or list(range(count))
    else:
        indices = list(np.linspace(0,count-1,min(12,count),dtype=int))
        for i in sorted(range(count), key=lambda i:-samples[i][1]):
            if all(abs(samples[i][0]-samples[j][0]) >= 1 for j in indices):
                indices.append(i)
            if len(indices) == 24:
                break
        indices.sort()

    # Decode only selected tiles at display resolution, keep source aspect ratio.
    cap = cv2.VideoCapture(str(video))
    cols = min(len(indices),4 if moments else 6)
    width = 224 if moments else 180
    tiles = []
    times = []
    try:
        while len(tiles)<len(indices) and cap.grab():
            t = cap.get(cv2.CAP_PROP_POS_MSEC)/1000
            if t < samples[indices[len(tiles)]][0]:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError('Cannot decode overview tile')
            h,w = frame.shape[:2]
            height = max(1,round(width*h/w))
            tile = cv2.resize(frame,(width,height),interpolation=cv2.INTER_AREA)
            tile = cv2.copyMakeBorder(tile,20,0,0,0,cv2.BORDER_CONSTANT)
            cv2.putText(tile,f'{t:.2f}s',(4,15),0,.45,(255,255,255),1,cv2.LINE_AA)
            tiles.append(tile)
            times.append(round(t,6))
    finally:
        cap.release()
    if len(tiles)!=len(indices):
        raise ValueError('Incomplete overview')
    while len(tiles)%cols:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)])
    path = folder/('moments.jpg' if moments else 'survey.jpg')
    if not cv2.imwrite(str(path),sheet,[1,87]):
        raise OSError(path)
    return dict(path=str(path.resolve()),sha256=file_digest(path),times=times,columns=cols)


def generate(runner, video, sha, name):
    return runner.run(name,runner.folder/(name+'.json'),
                      lambda:overview(video,runner.folder,name=='moments'),
                      inputs={'video':sha,'code':file_digest(__file__)})
