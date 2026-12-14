import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from reverse_video.audio_qc import assess,prefer_retry


class AudioTests(unittest.TestCase):
    def test_music_energy_alone_does_not_trigger_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'music.wav'
            sf.write(path,0.3*np.sin(np.arange(16000*5)*2*np.pi*440/16000),16000)
            result=assess({'words':[],'alignment':[{'unaligned_words':[]}]},path)
            self.assertTrue(result['energetic_gaps_for_review'])
            self.assertFalse(result['separation_retry'])

    def test_retry_cannot_win_by_dropping_most_words(self):
        original={'words':[{}]*100,'qc':{'unaligned_ratio':.1,'unaligned_count':10}}
        retry={'words':[{}]*10,'qc':{'unaligned_ratio':0,'unaligned_count':0,'alignment_errors':[]}}
        self.assertFalse(prefer_retry(original,retry))

    def test_multiple_alignment_losses_trigger_reviewable_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'speech.wav';sf.write(path,np.zeros(16000),16000)
            bundle={'words':[{'start':0,'end':1}]*10,
                    'alignment':[{'unaligned_words':[{'text':'a'}]*3,'alignment_error':'alignment failed'}]}
            self.assertTrue(assess(bundle,path)['separation_retry'])
