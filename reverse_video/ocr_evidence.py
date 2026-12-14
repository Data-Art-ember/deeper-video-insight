"""Additional original-resolution OCR evidence at explicitly requested source frames."""
import math
from PIL import Image
from .cache import file_digest,digest
from .io import read,write


def crop(folder,frame_id,bbox):
    from .ocr_review import box
    box(bbox);req=read(folder/'ocr_request.json');f=next(f for f in req['frames'] if f['id']==frame_id)
    if file_digest(f['path'])!=f['sha256']:raise ValueError('Source frame changed')
    with Image.open(f['path']) as im:
        w,h=im.size;region=im.crop((int(bbox[0]*w),int(bbox[1]*h),math.ceil(bbox[2]*w),math.ceil(bbox[3]*h)))
        path=folder/'crops'/f'{frame_id}_{digest(bbox)[:12]}.png';path.parent.mkdir(exist_ok=True);region.save(path)
    write(path.with_suffix('.json'),{'frame_id':frame_id,'source_sha256':req['source_sha256'],'bbox':bbox,'source_frame_sha256':f['sha256'],'path':str(path.resolve())})
    return path

