import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from reverse_video import audio_checkpoint,qa
from reverse_video.audio_flow import process
from reverse_video.cache import file_digest
from reverse_video.runtime import Runner
from reverse_video.io import write,read
import soundfile as sf
import numpy as np


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=d=Path(tmp.name)
        self.v=v=d/'v.mp4'
        v.write_bytes(b'video')
        self.wav=d/'original16k.wav'
        words=[dict(id='w',text='test',start=0,end=.5)]
        bundle=dict(words=words,alignment=[{}],raw_transcripts=['test'])
        with patch('reverse_video.media.mono',side_effect=lambda v,p:sf.write(p,np.zeros(16000),16000)):
            process(v,d,'vi','never',Runner(d,lambda *args:bundle))
        write(d/'master_video.json',dict(words=words,metadata=dict(source_sha256=file_digest(v))))

    def test_reuse_after_retire_and_invalidation(self):
        d,v=self.d,self.v
        self.assertTrue(audio_checkpoint.retire(d,v,'vi'))
        self.assertFalse(self.wav.exists())
        (d/'words.json').unlink()
        with patch('reverse_video.media.mono',side_effect=AssertionError),patch.object(Runner,'model',side_effect=AssertionError):
            process(v,d,'vi','never',Runner(d))
        self.assertEqual(read(d/'words.json')[0]['text'],'test')
        self.assertIsNone(audio_checkpoint.restore(d,v,'en'))
        v.write_bytes(b'other')
        self.assertIsNone(audio_checkpoint.restore(d,v,'vi'))
        v.write_bytes(b'video')
        write(d/'asr_original.json',{})
        self.assertIsNone(audio_checkpoint.restore(d,v,'vi'))

    def test_corrupt_asr_keeps_audio(self):
        write(self.d/'asr_original.json',{})
        self.assertFalse(audio_checkpoint.retire(self.d,self.v,'vi'))
        self.assertTrue(self.wav.exists())

    def test_foreign_wav_kept(self):
        self.wav.write_bytes(b'foreign')
        self.assertFalse(audio_checkpoint.retire(self.d,self.v,'vi'))
        self.assertEqual(self.wav.read_bytes(),b'foreign')

    def test_qa_provenance(self):
        entry=dict(name='A',role='example',confidence='possible',refs=['caption'])
        a=dict(audio_role='mixed',entities=[entry],observations=[])
        qa.validate(a,{},'some context')
        with self.assertRaises(ValueError):qa.validate(a,{},None)
        entry['refs']=['missing']
        with self.assertRaises(ValueError):qa.validate(a,{},'example')
        entry['refs']=['survey_1']
        qa.validate(a,{'survey_1':[1,1]},None)
        a['observations']=[dict(kind='overlay',text='test',refs=['caption'])]
        with self.assertRaises(ValueError):qa.validate(a,{},'example')
