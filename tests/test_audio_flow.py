import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from reverse_video.audio_flow import process
from reverse_video.io import read


class FakeRunner:
    def __init__(self):self.calls=[]
    def model(self,name,stage,source,target,*extra):
        self.calls.append(name)
        if stage=='separate':return '/unused/vocals.wav'
        missing=5 if name=='asr_original' else 0
        result={'words':[{'id':f'w{i}','text':'từ','start':i/30,'end':(i+1)/30} for i in range(30)],
                'raw_transcripts':['từ '*30], 'alignment':[{'unaligned_words':[{'text':'x'}]*missing,'alignment_error':None}]}
        from reverse_video.io import write
        write(target,result)
        return result
    def run(self,name,target,operation,inputs=None):return operation()


class FlowTests(unittest.TestCase):
    def test_auto_retry_keeps_both_bundles_and_selects_lower_alignment_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);runner=FakeRunner();(folder/'source.mp4').write_bytes(b'video')
            def mono(source,target):sf.write(target,np.zeros(16000),16000)
            with patch('reverse_video.audio_flow.media.mono',side_effect=mono),patch('reverse_video.audio_flow.media.audio'):
                status=process(folder/'source.mp4',folder,'vi','auto',runner)
            self.assertEqual(status['selected'],'separated_alignment_improved')
            self.assertTrue((folder/'asr_original.json').exists())
            self.assertTrue((folder/'asr_separated.json').exists())
            self.assertEqual(len(read(folder/'words.json')),30)
            self.assertNotIn('diarization',runner.calls)

    def test_never_policy_does_not_separate_even_if_alignment_is_bad(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);runner=FakeRunner();(folder/'source.mp4').write_bytes(b'video')
            with patch('reverse_video.audio_flow.media.mono',side_effect=lambda s,t:sf.write(t,np.zeros(16000),16000)):
                status=process(folder/'source.mp4',folder,'vi','never',runner)
            self.assertEqual(status['selected'],'original')
            self.assertNotIn('separation',runner.calls)

    def test_audio_has_no_speaker_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);runner=FakeRunner();(folder/'source.mp4').write_bytes(b'video')
            with patch('reverse_video.audio_flow.media.mono',side_effect=lambda s,t:sf.write(t,np.zeros(16000),16000)):
                process(folder/'source.mp4',folder,'vi','never',runner)
            self.assertEqual(runner.calls,['asr_original'])
