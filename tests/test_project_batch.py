import json
from pathlib import Path
import sys
import tempfile
import unittest

from reverse_video.io import write,read,jsonl
from reverse_video.project_batch import collect


class ProjectBatchTest(unittest.TestCase):
    def test_resume_pending_invalid_and_changed_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            out=root/'results'
            prompt=root/'prompt.md'
            prompt.write_text('test')
            schema=root/'schema.json'
            write(schema,dict(project_id='test',schema_version='1',
                              fields=dict(topic=dict(description='Topic',value_schema=dict(type='string')))))
            for name in ('a','b','c'):
                d=root/name
                d.mkdir()
                mentions=dict(items=[],limitations='none verified')
                write(d/'core_manifest.json',dict(video_id=name,source_sha256=name,core_revision='r',evidence_ids=['w']))
                write(d/'llm_brief.json',dict(narrative=dict(mentions=mentions,summary='test')))
                write(d/'qa.json',dict(video_id=name,source_sha256=name,mentions=mentions,review='sufficient',
                                       transcript=[],evidence_seconds={},**({'products':{'status':'pending'}} if name=='c' else {})))
            args=(root,schema,prompt,out)
            self.assertEqual(len(collect(*args)['waiting']),3)
            replies=[]
            for name in ('a','b'):
                q=read(out/name/'request.json')
                reply={k:q[k] for k in ('request_id','project_id','video_id','core_revision')}
                reply['answers']=dict(topic=dict(status='found',value='test',
                    evidence_refs=[dict(video_id=name,core_revision='r',evidence_id='w')]))
                replies.append(reply)
            saved=root/'answers.jsonl'
            jsonl(saved,[replies[0],dict(replies[1],answers={})])
            status=collect(*args,responses=saved)
            self.assertEqual((status['completed'],len(status['errors'])),(1,1))
            worker=[sys.executable,'-c','import sys,json; q=json.load(sys.stdin); assert q["video_id"]=="b"; print('+repr(json.dumps(replies[1]))+')']
            self.assertEqual(collect(*args,worker=worker)['completed'],2)
            self.assertEqual(collect(*args,worker=['missing-binary'])['errors'],[])
            self.assertEqual(len((out/'project_results.jsonl').read_text().splitlines()),2)
            prompt.write_text('new question')
            status=collect(*args,responses=saved)
            self.assertEqual((status['completed'],len(status['waiting']),len(status['errors'])),(0,3,2))
