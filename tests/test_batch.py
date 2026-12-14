import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from reverse_video.batch import main
from reverse_video.io import read


class BatchTests(unittest.TestCase):
    def test_runs_all_files_sequentially_and_reports_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();out=root/'out'
            (source/'a video.mp4').write_bytes(b'a');(source/'b.mp4').write_bytes(b'b')
            (source/'ignore.txt').write_text('ignore')
            calls=[]
            def run(cmd,loader):
                calls.append(cmd)
                if len(calls)==1:raise ValueError('invalid clip')
                return 0
            with patch('sys.argv',['batch',str(source),'--out',str(out)]),patch('reverse_video.batch.run_video',side_effect=run):
                with self.assertRaises(SystemExit) as e:main()
            self.assertEqual(e.exception.code,1)
            self.assertEqual(len(calls),2)
            self.assertNotIn('--speakers',calls[0])
            self.assertTrue(any('a video.mp4' in part for part in calls[0]))
            status=read(out/'batch_status.json')
            self.assertTrue(status['complete'])
            self.assertEqual([v['exit_code'] for v in status['videos']],[1,0])

    def test_interrupt_resume_and_lazy_load(self):
        from reverse_video.runtime import Runner
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            out = source/'out'
            for name in ('a','b','c'):
                (source/(name+'.mp4')).write_bytes(name.encode())
            def run(cmd, loader):
                target = Path(cmd[2])
                target.mkdir(exist_ok=True)
                Runner(target,loader).model('asr_original','asr',Path(cmd[0]),
                                            target/'asr_original.json','--language','vi')
                return 0

            def transcribe(path, language, log):
                if path.stem=='b' and mock.call_count==2:
                    raise KeyboardInterrupt
                return {'words':[]}

            with patch('sys.argv',['batch',str(source),'--out',str(out)]), \
                 patch('reverse_video.batch.run_video',side_effect=run), \
                 patch('reverse_video.batch_asr.BatchASR.__call__',side_effect=transcribe) as mock:
                with self.assertRaises(KeyboardInterrupt):
                    main()
                self.assertFalse(read(out/'batch_status.json')['complete'])
                main()
                main()
                self.assertEqual([c.args[0].stem for c in mock.call_args_list],['a','b','b','c'])
                self.assertTrue(read(out/'batch_status.json')['complete'])
