import tempfile
import unittest
from pathlib import Path
from reverse_video.io import write, read, jsonl
from reverse_video.export import assemble


class ExportTests(unittest.TestCase):
    def test_alignment_unicode_and_visual_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            write(d/'shots.json', [{'id':'shot_0','type':'shot','start':0,'end':2}])
            write(d/'words.json', [{'id':'word_0','type':'word','start':0.5,'end':1,'text':'Việt\u2028Nam\u0085'}])
            write(d/'speakers.json', [{'id':'turn_0','type':'speaker_turn','start':0,'end':1.5,'speaker':'S0'}])
            jsonl(d/'visual.jsonl', [{'shot_id':'shot_0','description':'Chữ\u2029trên ảnh','ocr':[]}])
            result = assemble(d, {'duration': 1.8}, 'test.mp4', d/'visual.jsonl')
            self.assertEqual(result['shots'][0]['end'], 1.8)
            self.assertEqual(result['shots'][0]['raw_model_range'], [0, 2])
            self.assertIn('reviewed_samples', (d/'vision_requests.jsonl').read_text())
            self.assertNotIn('speaker',result['words'][0])
            self.assertEqual(result['words'][0]['shot_ids'], ['shot_0'])
            with (d/'events.jsonl').open() as f:
                self.assertEqual(len(list(f)), 4)
            self.assertEqual(read(d/'master_video.json')['status']['vision'], 'reviewed_samples')

    def test_unknown_visual_shot_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            write(d/'shots.json', [])
            jsonl(d/'v.jsonl', [{'shot_id':'bad', 'description':'x'}])
            with self.assertRaises(ValueError):
                assemble(d, {}, 'test', d/'v.jsonl')


if __name__ == '__main__':
    unittest.main()
