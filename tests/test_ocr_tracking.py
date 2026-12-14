import tempfile
import unittest
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from reverse_video.text_tracking import track
from reverse_video.ocr_review import request,accept,crop
from reverse_video.io import read,write


class OCRTests(unittest.TestCase):
    def frames(self):
        return [{'id':str(i),'frame_index':i,'time':i*.2,'frame_end':i*.2+.04,'path':'frame'} for i in range(8)]

    def observation(self,i,text='A',bbox=None):
        return {'frame_id':str(i),'checked_regions':[[0,0,1,1]],'items':[] if text is None else [{'text':text,'bbox':bbox or [.1,.4,.9,.6]}]}

    def test_change_reappearance_and_reviewed_absence(self):
        rows=track([self.observation(i,t) for i,t in enumerate(['A','A','B',None,'A'])],self.frames(),2)
        self.assertEqual([r['text'] for r in rows],['A','B','A'])
        self.assertEqual(rows[0]['last_seen'],.2)
        self.assertEqual(rows[0]['end_boundary_interval'],[.2,.4])
        self.assertEqual(len(rows[0]['evidence_frames']),2)

    def test_unreadable_is_not_absent_and_gaps_not_continuous(self):
        unclear=self.observation(1,None);unclear['unreadable_regions']=[[0,0,1,1]]
        rows=track([self.observation(0),unclear,self.observation(4)],self.frames(),2)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['unverified_gaps'],[[0,.8]])
        self.assertEqual(rows[0]['end_boundary_status'],'not_refined')

    def test_same_word_in_two_locations_is_separate(self):
        o=self.observation(0);o['items'].append({'text':'A','bbox':[.1,.1,.9,.2]})
        self.assertEqual(len(track([o],self.frames(),2)),2)

    def test_static_scene_middle_text_and_original_crop(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);video=p/'v.mp4';writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),10,(100,200))
            for i in range(20):
                frame=np.zeros((200,100,3),np.uint8)
                if 4<=i<=6:cv2.putText(frame,'ABC',(5,100),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),2)
                writer.write(frame)
            writer.release()
            from reverse_video.screenshots import extract
            from reverse_video.cache import file_digest
            write(p/'metadata.json',{'duration':2,'fps':10})
            req=extract(video,p,[{'start':.4,'end':.7,'question':'Read ABC'}],file_digest(video),2)
            self.assertEqual(len(req['frames']),1)
            fid=req['frames'][0]['id']
            o={'frame_id':fid,'checked_regions':[[0,0,1,1]],'items':[{'text':'ABC','bbox':[.05,.4,.9,.55]}]}
            response={'request_id':req['request_id'],'source_sha256':req['source_sha256'],'reviewer':'test','observations':[o]}
            events,coverage=accept(p,req,response,2)
            self.assertEqual(coverage['reviewed_frames'],1);self.assertFalse(coverage['all_text_in_video_confirmed'])
            self.assertEqual(events[0]['text'],'ABC')
            path=crop(p,fid,[0,.4,1,.6])
            with Image.open(path) as im:self.assertEqual(im.size,(100,40))
            with self.assertRaises(ValueError):accept(p,req,dict(response,source_sha256='wrong'),2)
            o['items'][0]['bbox']=[-1,0,1,1]
            with self.assertRaises(ValueError):accept(p,req,response,2)
            o['items'][0]['bbox']=[.05,.4,.9,.55]
            Path(next(f for f in req['frames'] if f['id']==fid)['path']).write_bytes(b'changed')
            with self.assertRaises(ValueError):accept(p,req,response,2)
