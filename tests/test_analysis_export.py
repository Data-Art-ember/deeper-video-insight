import tempfile
import unittest
from pathlib import Path
from reverse_video.io import write,read,jsonl
from reverse_video.export import assemble
from reverse_video.batch import build_catalog


class AnalysisTests(unittest.TestCase):
    def prepare(self,folder):
        write(folder/'shots.json',[{'id':'s','type':'shot','start':0,'end':2}])
        write(folder/'words.json',[{'id':'w','type':'word','start':0,'end':1,'text':'Tori'}])
        write(folder/'input.json',{'config':{'source_sha256':'source123'}})
        jsonl(folder/'t.jsonl',[{'id':'t','text':'Torriden','start':0,'end':2,'evidence_frames':['frame.jpg']}])
        jsonl(folder/'b.jsonl',[{'name':'Torriden','source_sha256':'source123','role':'promoted',
            'role_basis':'Video introduces this product','reviewer':'agent',
            'evidence':[{'ref_id':'t','modality':'text','quote':'Torriden','identity_status':'confirmed'},
                        {'ref_id':'w','modality':'voice','quote':'Tori','identity_status':'possible_reference'}]}])

    def test_brief_preserves_evidence_and_discards_technical_arrays(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.prepare(d)
            m=assemble(d,{'duration':2,'frame_timestamps':[0,.1],'probe':{'large':'data'}},'video',text_review=d/'t.jsonl',brand_review=d/'b.jsonl')
            brief=read(d/'llm_brief.json')
            self.assertEqual(set(brief),{'shots','words','visuals','text_events'})
            self.assertEqual(brief['words'][0]['text'],'Tori')
            self.assertNotIn('probe',m['metadata']);self.assertNotIn('frame_timestamps',m['metadata'])
            self.assertNotIn('raw_shots',m)
            b=read(d/'brands.json')['brands'][0]
            self.assertEqual(b['evidence'][1]['identity_status'],'possible_reference')
            self.assertEqual(b['evidence'][0]['end'],2)

    def test_wrong_source_and_fabricated_quote_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.prepare(d)
            with (d/'b.jsonl').open() as f:
                import json
                brand=json.loads(next(f))
            for field,value in [('source_sha256','wrong')]:
                changed=dict(brand);changed[field]=value;jsonl(d/'bad.jsonl',[changed])
                with self.assertRaises(ValueError):
                    assemble(d,{'duration':2},'video',text_review=d/'t.jsonl',brand_review=d/'bad.jsonl')
            brand['evidence'][0]['quote']='invented';jsonl(d/'bad.jsonl',[brand])
            with self.assertRaises(ValueError):
                assemble(d,{'duration':2},'video',text_review=d/'t.jsonl',brand_review=d/'bad.jsonl')

    def test_no_review_is_unknown_not_no_brands(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.prepare(d)
            m=assemble(d,{'duration':2},'video')
            self.assertEqual(m['status']['brands'],'awaiting_agent_review')

    def test_catalog_keeps_video_identity_and_review_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ['a','b']:
                d=root/name;d.mkdir();self.prepare(d);assemble(d,{'duration':2},name)
            rows=build_catalog(root)
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]['llm_brief'],'a/llm_brief.json')
            self.assertEqual(rows[1]['status']['brands'],'awaiting_agent_review')
