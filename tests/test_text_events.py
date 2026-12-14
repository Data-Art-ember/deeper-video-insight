import tempfile
import unittest
from pathlib import Path
from reverse_video.io import jsonl,write
from reverse_video.reviews import text_events
from reverse_video.export import assemble


class TextTests(unittest.TestCase):
    def test_text_changes_inside_one_shot(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);write(p/'shots.json',[{'id':'s','type':'shot','start':0,'end':3}])
            rows=[{'id':'a','text':'Việt\u2028Nam','start':0,'end':1,'evidence_frames':['a.jpg']},
                  {'id':'b','text':'Chữ khác','start':1,'end':3,'evidence_frames':['b.jpg']}]
            jsonl(p/'review.jsonl',rows)
            master=assemble(p,{'duration':3},'video',text_review=p/'review.jsonl')
            self.assertEqual(len(master['shots']),1)
            self.assertEqual(len(master['text_events']),2)
            self.assertEqual(master['text_events'][0]['end'],1)
            self.assertEqual(master['text_events'][0]['text'],'Việt\u2028Nam')

    def test_invalid_text_range_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'t.jsonl';jsonl(p,[{'text':'x','start':0,'end':4,'evidence_frames':['x']}])
            with self.assertRaises(ValueError):text_events(p,3)
