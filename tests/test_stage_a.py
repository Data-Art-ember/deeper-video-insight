import tempfile
import unittest
from pathlib import Path
from reverse_video.runtime import Runner
from reverse_video.io import write,read,jsonl
from reverse_video.core_contract import validate
from reverse_video.project_contract import prepare,accept


class StageATests(unittest.TestCase):
    def test_cache_inputs_output_integrity_and_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);r=Runner(d);calls=[]
            def run():calls.append(1);return {'n':len(calls)}
            self.assertEqual(r.run('x',d/'x.json',run,inputs={'language':'vi'})['n'],1)
            r.run('x',d/'x.json',run,inputs={'language':'vi'});self.assertEqual(len(calls),1)
            r.run('x',d/'x.json',run,inputs={'language':'en'});self.assertEqual(len(calls),2)
            write(d/'x.json',{'corrupt':True})
            r.run('x',d/'x.json',run,inputs={'language':'en'});self.assertEqual(len(calls),3)
            audio=d/'a.wav'
            def extract():audio.write_bytes(b'a');return {'path':str(audio)}
            r.run('extract',d/'extract.json',extract);audio.unlink()
            r.run('extract',d/'extract.json',extract);self.assertTrue(audio.exists())

    def test_project_prompt_changes_do_not_call_media_and_bad_refs_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);core=d/'core';core.mkdir()
            write(core/'core_manifest.json',{'video_id':'v','source_sha256':'sha','core_revision':'rev','evidence_ids':['w']})
            write(core/'llm_brief.json',{'words':[{'id':'w','text':'test'}]})
            write(d/'schema.json',{'project_id':'education','schema_version':'1','fields':{'topic':{'description':'Topic','value_schema':{'type':'string'}}}})
            prompt=d/'prompt.md';prompt.write_text('Full approved prompt\nKeep this line.\n')
            a=prepare(core,d/'schema.json',prompt,d/'a')
            self.assertEqual(a['prompt'],prompt.read_text())
            response={k:a[k] for k in ('request_id','project_id','video_id','core_revision')}
            response['answers']={'topic':{'status':'found','value':'test','evidence_refs':[{'video_id':'v','core_revision':'rev','evidence_id':'w'}]}}
            self.assertEqual(accept(a,response)['status'],'validated_chat_result')
            prompt.write_text('Changed question')
            b=prepare(core,d/'schema.json',prompt,d/'b')
            self.assertNotEqual(a['request_id'],b['request_id']);self.assertEqual(a['core_revision'],b['core_revision'])
            response['answers']['topic']['evidence_refs'][0]['evidence_id']='invented'
            with self.assertRaises(ValueError):accept(a,response)
            with self.assertRaises(ValueError):accept(b,response)

    def test_wrong_review_source_fails(self):
        master={'metadata':{'source_sha256':'real','duration':2},'shots':[],'words':[],
                'visuals':[],'text_events':[{'id':'t','start':0,'end':1,'source_sha256':'wrong'}]}
        with self.assertRaises(ValueError):validate(master)

    def test_chat_contract_is_bound_to_core_and_response_id(self):
        from reverse_video.chat_contract import validate_request,validate_response
        manifest={'source_sha256':'s','core_revision':'r','evidence_ids':['frame1']}
        request={'contract_version':'chat-review-1','request_id':'q','source_sha256':'s','core_revision':'r',
          'task':'visual_ocr','evidence_refs':['frame1'],'response_schema':{'type':'object','required':['text']},'prompt':'Read this image'}
        validate_request(request,manifest)
        response={'request_id':'q','source_sha256':'s','core_revision':'r','result':{'text':'hello'}}
        self.assertEqual(validate_response(request,response),{'text':'hello'})
        response['source_sha256']='other'
        with self.assertRaises(ValueError):validate_response(request,response)
