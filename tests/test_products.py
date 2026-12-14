import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from reverse_video.runtime import Runner
from reverse_video.product_review import review
from reverse_video.io import read,write
from reverse_video import product_frames as frames


class Products(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.runner=Runner(self.folder)
        write(self.folder/'survey.json',dict(times=[0]))
        self.base=dict(source_sha256='sha',request_id='r',duration=6)
        self.frame=np.zeros((60,100,3),np.uint8)
        self.frame[:,:25]=255
        mock=patch.object(frames,'samples',side_effect=lambda v,a,b:
                          ((t,self.frame) for t in np.arange(a,b,.125)))
        self.sample=mock.start()
        self.addCleanup(mock.stop)

    def run_review(self,reply=None):
        return review(self.runner,'clip',self.base,reply)

    def reply(self,decision,**params):
        req=read(self.folder/'product_request.json')
        return dict(request_id=req['request_id'],source_sha256='sha',reviewer='tester',
                    decision=decision,**params)

    def test_bounded_zoom_close_resume_and_integrity(self):
        first=self.run_review()
        self.assertEqual((first['tiles'],first['samples']),(2,48))
        self.assertEqual(first,self.run_review())
        self.assertEqual(self.sample.call_count,1)
        zoom=dict(start=2,end=2.5,region=[0,0,.5,1],mirror=True)
        r=self.run_review(self.reply('zoom',window=zoom))
        self.assertEqual((r['round'],r['tiles']),(2,6))
        req=read(self.folder/'product_request.json')
        img=list(req['images'].values())[-1]
        preview=next(iter(req['images'].values()))
        self.assertEqual(Path(preview['path']).read_bytes()[8:12],b'WEBP')
        self.assertEqual(Path(img['path']).read_bytes()[:2],b'\xff\xd8')
        tile=frames.cv.imread(img['path'])
        self.assertLess(tile[30,3,0],5)
        self.assertGreater(tile[30,45,0],250)
        ref=list(req['evidence'])[-1]
        entity=dict(name='A',role='shelf',confidence='possible',refs=[ref])
        done=self.run_review(self.reply('sufficient',summary='A',limitations='partial',entities=[entity]))
        Path(img['path']).write_bytes(b'corrupt')
        self.assertEqual(done,self.run_review())
        self.assertEqual(done['evidence_seconds'][ref],[2.375]*2)
        self.assertEqual(self.sample.call_count,3)

    def test_legacy_review_uses_same_jpeg_and_request(self):
        write(self.folder/'product_request.json',dict(base_id='r',images={'first':dict(window=None,path='old.jpg')}))
        self.run_review()
        req=read(self.folder/'product_request.json')
        preview=next(iter(req['images'].values()))
        self.assertTrue(preview['path'].endswith('.jpg'))
        done=self.run_review(self.reply('uncertain',summary='?',limitations='unclear',entities=[]))
        Path(preview['path']).unlink()
        self.assertEqual(done,self.run_review())
        self.assertEqual(req['request_id'],done['request_id'])
        self.assertFalse(list(self.folder.glob('*.webp')))

    def test_preview_repair_and_zoom_encoding(self):
        original=self.run_review()
        req=read(self.folder/'product_request.json')
        page=next(iter(req['images'].values()))
        Path(page['path']).write_bytes(b'bad')
        self.assertEqual(original,self.run_review())
        self.assertEqual(self.sample.call_count,2)
        self.assertTrue(Path(page['path']).is_file())

    def test_invalid_evidence_and_window_do_not_close(self):
        self.run_review()
        for item in [self.reply('zoom',window=dict(start=0,end=3)),
                     self.reply('zoom',window=dict(start=1,end=2,region=[0,0,2,1])),
                     self.reply('uncertain',summary='?',limitations='?',entities=[dict(refs=['caption'])]),
                     dict(self.reply('uncertain'),source_sha256='bad')]:
            with self.assertRaises(ValueError):
                self.run_review(item)
        self.assertEqual(self.run_review()['round'],1)

    def test_prompt_once_for_folder_and_explicit_choice(self):
        from reverse_video.batch import main
        for i in range(2):
            (self.folder/f'{i}.mp4').write_bytes(b'x')
        for flags,ask,expected in [([],0,False),(['--ask-products'],1,True),(['--deep-products'],0,True)]:
            args=['batch',str(self.folder),'--out',str(self.folder/'out')]+flags
            with patch('sys.argv',args),patch('builtins.input',return_value='Có') as prompt,patch(
                    'reverse_video.batch.run_video',return_value=0) as run:
                main()
                self.assertEqual(prompt.call_count,ask)
                self.assertEqual(run.call_count,2)
                for call in run.call_args_list:
                    self.assertEqual('--deep-products' in call.args[0],expected)

class ProductIntegration(unittest.TestCase):
    def test_cli_default_opt_in_resume_and_disable(self):
        from reverse_video.__main__ import run_video
        from reverse_video.batch import build_catalog
        from reverse_video.monitor import render
        import cv2
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/'out'
            src=root/'demo.mp4'
            writer=cv2.VideoWriter(str(src),cv2.VideoWriter_fourcc(*'mp4v'),10,(128,192))
            for i in range(40):
                writer.write(np.full((192,128,3),i*4,np.uint8))
            writer.release()
            args=[str(src),'--out',str(folder)]
            run_video(args)
            self.assertFalse((folder/'product_request.json').exists())
            base=read(folder/'agent_request.json')
            r=root/'reply.json'
            write(r,dict(request_id=base['request_id'],source_sha256=base['source_sha256'],
                         reviewer='tester',decision='sufficient',summary='example',
                         beats=[dict(start=0,end=4,role='info',text='example',refs=['survey_0'])]))
            run_video(args+['--agent-response',str(r),'--deep-products'])
            self.assertFalse((folder/'product_request.json').exists())
            self.assertEqual(read(folder/'run_status.json')['products'],'pending_mentions')
            m=dict(brand='A',role='review',subject='cream',basis='overlay',sentiment=None,
                   focus='A cream',refs=['survey_0'],reason='Shown in overlay')
            write(r,dict(request_id=base['request_id'],source_sha256=base['source_sha256'],
                         reviewer='tester',mentions=dict(items=[m],limitations='')))
            run_video(args+['--mention-response',str(r),'--deep-products'])
            req=read(folder/'product_request.json')
            self.assertEqual(read(folder/'agent_request.json')['request_id'],base['request_id'])
            write(root/'batch_status.json',dict(videos=[dict(video_id='out',status='complete')]))
            self.assertIn('Chờ rà nhãn',render(root))
            ref=next(iter(req['evidence']))
            write(r,dict(request_id=req['request_id'],source_sha256=req['source_sha256'],
                         reviewer='tester',decision='sufficient',summary='example',limitations='partial',
                         entities=[dict(name='A',role='review',brand='A',target='m0',confidence='possible',refs=[ref])]))
            run_video(args+['--product-response',str(r)])
            build_catalog(root)
            self.assertIn(ref,read(folder/'core_manifest.json')['evidence_ids'])
            self.assertIn(ref.rsplit('_',1)[0]+'.webp',(root/'QA.md').read_text())
            self.assertIn('Đủ bằng chứng',render(root))
            with patch.object(frames,'sheet',side_effect=AssertionError('unneeded decoding')):
                run_video(args)
                self.assertEqual(read(folder/'qa.json')['products']['status'],'sufficient')
                run_video(args+['--standard-only'])
                self.assertNotIn('products',read(folder/'qa.json'))
                run_video(args+['--deep-products'])
                self.assertEqual(read(folder/'qa.json')['products']['status'],'sufficient')
