import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import cv2,numpy as np
from reverse_video.io import read,write,jsonl
from reverse_video.cache import file_digest
from reverse_video.transcript_review import accept
from reverse_video.transcript_flow import execute
from reverse_video.screenshots import extract


class TranscriptFirstTests(unittest.TestCase):
    def fixture(self,p):
        video=p/'v.mp4';writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),10,(64,96))
        for i in range(40):writer.write(np.full((96,64,3),i*5,np.uint8))
        writer.release();out=p/'out';out.mkdir()
        args=SimpleNamespace(language='vi',separation='never',caption_md=None,caption_video_id=None,
             transcript_response=None,ocr_response=None,visual=None,brand_review=None)
        return video,out,args

    def fake_audio(self,video,folder,*args):
        write(folder/'words.json',[{'id':'w0','type':'word','start':.5,'end':1.5,'text':'DEMO'}])

    def response(self,out,decision='needs_visual',windows=None):
        req=read(out/'transcript_review_request.json')
        return {'request_id':req['request_id'],'source_sha256':req['source_sha256'],'reviewer':'test',
            'decision':decision,'summary':'Review supported evidence only',
            'windows':windows if windows is not None else [{'start':.5,'end':2.5,'question':'Confirm name','evidence_refs':[req['transcript'][0]['id']]}]}

    def test_real_flow_audio_first_no_images_then_only_requested_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            video,out,a=self.fixture(Path(tmp))
            with patch('reverse_video.transcript_flow.process',side_effect=self.fake_audio),patch('reverse_video.transcript_flow.media.probe',return_value={'duration':4,'fps':10,'has_audio':True,'width':64,'height':96}),patch('reverse_video.runtime.Runner.model',side_effect=AssertionError('No shot worker')):
                self.assertEqual(execute(a,video,out),0)
                self.assertEqual(list(out.rglob('*.jpg')),[out/'survey.jpg'])
                self.assertNotIn('frame_timestamps',read(out/'metadata.json'))
                self.assertEqual(read(out/'master_video.json')['status']['vision'],'not_requested')
                self.assertEqual(read(out/'shots.json'),[])
                reply=Path(tmp)/'reply.json';write(reply,self.response(out));a.transcript_response=reply
                execute(a,video,out);req=read(out/'ocr_request.json')
                self.assertEqual([f['time'] for f in req['frames']],[.5,1.5])
                self.assertEqual(len(list(out.rglob('*.jpg'))),3)
                execute(a,video,out);self.assertEqual(len(list(out.rglob('*.jpg'))),3)
                self.assertEqual(read(out/'run_status.json')['agent_review'],'awaiting_visual_review')

    def test_sufficient_review_never_extracts_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            video,out,a=self.fixture(Path(tmp))
            with patch('reverse_video.transcript_flow.process',side_effect=self.fake_audio),patch('reverse_video.transcript_flow.media.probe',return_value={'duration':4,'fps':10,'has_audio':True,'width':64,'height':96}):
                execute(a,video,out);reply=Path(tmp)/'reply.json'
                write(reply,self.response(out,'sufficient',[]));a.transcript_response=reply
                execute(a,video,out)
                self.assertEqual(list(out.rglob('*.jpg')),[out/'survey.jpg'])
                self.assertEqual(read(out/'run_status.json')['agent_review'],'transcript_reviewed')

    def test_review_rejects_cross_source_invalid_windows_and_refs(self):
        req={'request_id':'r','source_sha256':'sha','duration':4,'transcript':[{'id':'t','start':1,'end':2}]}
        base={'request_id':'r','source_sha256':'sha','reviewer':'x','summary':'x','decision':'needs_visual',
              'windows':[{'start':1,'end':2,'question':'x','evidence_refs':['t']}]}
        accept(req,base)
        for edits in [{'source_sha256':'other'},{'request_id':'other'},{'windows':[{'start':1,'end':5,'question':'x'}]},
                      {'windows':[{'start':1,'end':2,'question':'x','evidence_refs':['invented']}]},
                      {'windows':[{'start':2,'end':3,'question':'x','evidence_refs':['t']}]},
                      {'decision':'sufficient'},{'windows':[]}]:
            with self.assertRaises(ValueError):accept(req,{**base,**edits})
        with self.assertRaises(ValueError):accept({**req,'transcript':[]},{**base,'decision':'sufficient','windows':[]})

    def test_silent_video_has_no_asr_or_false_sufficient_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            video,out,a=self.fixture(Path(tmp))
            with patch('reverse_video.transcript_flow.process',side_effect=AssertionError('Silent video must not run ASR')):
                execute(a,video,out)
            self.assertEqual(read(out/'master_video.json')['status']['asr'],'not_applicable_no_audio')
            self.assertEqual(read(out/'transcript_review_request.json')['transcript'],[])
            self.assertEqual(list(out.rglob('*.jpg')),[out/'survey.jpg'])

    def test_overlap_windows_deduplicated_and_wrong_video_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            video,out,_=self.fixture(Path(tmp));sha=file_digest(video)
            req=extract(video,out,[{'start':.5,'end':2.5},{'start':1,'end':3}],sha,4)
            self.assertEqual([round(f['time'],2) for f in req['frames']],[.5,1.5,2.5])
            self.assertTrue(all(f['preview_path']==f['path'] for f in req['frames']))
            self.assertEqual(req['unfulfilled_sample_times'],[])
            with self.assertRaises(ValueError):extract(video,out,[{'start':0,'end':1}],'wrong',4)

    def test_visual_observations_bound_to_frames_and_imported(self):
        with tempfile.TemporaryDirectory() as tmp:
            video,out,a=self.fixture(Path(tmp))
            with patch('reverse_video.transcript_flow.process',side_effect=self.fake_audio),patch('reverse_video.transcript_flow.media.probe',return_value={'duration':4,'fps':10,'has_audio':True,'width':64,'height':96}):
                execute(a,video,out);reply=Path(tmp)/'reply.json';write(reply,self.response(out));a.transcript_response=reply;execute(a,video,out)
                req=read(out/'ocr_request.json');ocr=Path(tmp)/'ocr.json'
                write(ocr,{'request_id':req['request_id'],'source_sha256':req['source_sha256'],'reviewer':'test','observations':[
                    {'frame_id':req['frames'][0]['id'],'checked_regions':[[0,0,1,1]],'items':[{'text':'DEMO','bbox':[0,0,1,1]}]}]})
                visual=Path(tmp)/'visual.jsonl';jsonl(visual,[{'id':'v1','source_sha256':req['source_sha256'],'frame_ids':[req['frames'][0]['id']],'description':'Observed sample'}])
                a.ocr_response=ocr;a.visual=visual;execute(a,video,out);m=read(out/'master_video.json')
                self.assertEqual(m['visuals'][0]['start'],.5)
                self.assertEqual(m['text_events'][0]['text'],'DEMO')
                self.assertEqual(m['status']['vision'],'reviewed_requested_samples')
                self.assertFalse(m['text_coverage']['all_text_in_video_confirmed'])
                self.assertIn(req['frames'][0]['id'],read(out/'core_manifest.json')['evidence_ids'])
                a.visual=None;a.ocr_response=None;execute(a,video,out)
                self.assertEqual(read(out/'master_video.json')['visuals'][0]['description'],'Observed sample')




    def test_survey_rounds_resume_and_reject_wrong_evidence(self):
        from reverse_video.agent_review import review
        from reverse_video.runtime import Runner
        with tempfile.TemporaryDirectory() as tmp:
            video,out,args=self.fixture(Path(tmp))
            execute(args,video,out)
            base=read(out/'transcript_review_request.json')
            runner=Runner(out)
            def send(decision,**kwargs):
                req=read(out/'agent_request.json')
                reply=dict(request_id=req['request_id'],source_sha256=base['source_sha256'],
                           decision=decision,summary='check',reviewer='tester',**kwargs)
                return review(runner,video,base,reply)
            self.assertFalse((out/'moments.jpg').exists())
            self.assertEqual(send('moments')['round'],2)
            windows=[dict(start=1,end=2,question='Check title',sample_fps=4,evidence_refs=[])]
            result=send('needs_visual',windows=windows)
            self.assertEqual(len(result['images']),6)
            beat=dict(start=0,end=4,role='hook',text='Opening',refs=['unknown'])
            with self.assertRaises(ValueError):
                send('sufficient',beats=[beat])
            beat['refs']=['survey_0','ocr_frame_0000010']
            done=send('sufficient',beats=[beat])
            self.assertEqual(done,review(runner,video,base,None))
            self.assertEqual(done['round'],3)

if __name__=='__main__':unittest.main()
