import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote
from reverse_video.caption_markdown import parse,select
from reverse_video.post_context import attach
from reverse_video.export import assemble
from reverse_video.io import read,write
from reverse_video.project_contract import prepare,accept


def entry(post,filename,caption):
    block='Chưa lấy được caption; không đồng nghĩa bài không có caption.' if caption is None else '````text\n'+caption+'\n````'
    return f'## 1. {post}\n\nLink gốc: https://www.tiktok.com/@test/video/{post}  \nKênh: @test  \nNgày đăng: 09/12/2026 12:00:00 (VN)  \nFile: [{filename}]({quote(filename)}) — 1 MiB\n\nCaption gốc:\n\n{block}\n\nTrạng thái: complete\n'


def core(p,sha='s'):
    write(p/'input.json',{'config':{'source_sha256':sha}})
    write(p/'shots.json',[{'id':'shot','type':'shot','start':0,'end':2}])
    write(p/'words.json',[{'id':'w','type':'word','text':'lời nói','start':0,'end':1,'speaker':'OLD','assignment_status':'ambiguous'}])
    return assemble(p,{'duration':2},str(p/'123.mp4'))


class ContextTests(unittest.TestCase):
    def test_preserves_caption_characters_and_fenced_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);caption='  😇 Nguyên văn\n## 2. 999\nLink gốc: giả\n```\n#hashtag\u2028dòng\n'
            md=p/'QC.md';md.write_bytes(entry('123','có dấu.mp4',caption).encode())
            rows=parse(md);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['caption'],caption)
            row,basis=select(rows,p/'có dấu.mp4');self.assertEqual(basis,'exact_file_path');self.assertTrue(row['url'].endswith('/123'))

    def test_resume_keeps_mapping_identity_until_caption_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);md=p/'QC.md';md.write_text(entry('123','123.mp4','caption'))
            original=attach(p,p/'123.mp4','source',md)
            self.assertEqual(attach(p,p/'123.mp4','source'),original)
            md.write_text(entry('123','123.mp4','changed caption'))
            self.assertEqual(attach(p,p/'123.mp4','source')['caption'],'changed caption')

    def test_preserves_crlf_in_caption(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'QC.md';caption='dòng 1\r\ndòng 2\r\n';p.write_bytes(entry('123','123.mp4',caption).encode())
            self.assertEqual(parse(p)[0]['caption'],caption)

    def test_empty_missing_and_malformed_differ(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'QC.md'
            for value,status in [('', 'empty'),(None,'not_obtained')]:
                p.write_text(entry('123','123.mp4',value));self.assertEqual(parse(p)[0]['status'],status)
            p.write_text(entry('123','123.mp4','x').replace('\nx\n````','\nx'))
            self.assertEqual(parse(p)[0]['status'],'invalid_caption_block')

    def test_renamed_requires_explicit_mapping_and_duplicates_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);rowsfile=p/'QC.md';rowsfile.write_text(entry('123','123.mp4','first')+entry('456','456.mp4','second'))
            rows=parse(rowsfile);self.assertIsNone(select(rows,p/'renamed.mp4')[0])
            self.assertEqual(select(rows,p/'renamed.mp4','456')[0]['caption'],'second')
            rowsfile.write_text(entry('123','123.mp4','a')+entry('123','123.mp4','b'))
            out=attach(p,p/'123.mp4','s',rowsfile);self.assertEqual(out['status'],'ambiguous_match');self.assertIsNone(out['caption'])

    def test_optional_missing_file_and_no_match_do_not_block_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);out=attach(p,p/'123.mp4','s',p/'missing.md');self.assertEqual(out['status'],'unavailable')
            m=core(p);self.assertEqual(m['post_context']['status'],'unavailable');self.assertEqual(len(m['words']),1)
            md=p/'QC.md';md.write_text(entry('456','456.mp4','other'))
            self.assertEqual(attach(p,p/'123.mp4','s',md)['status'],'not_matched')

    def test_auto_discovery_and_caption_update_change_core_not_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);md=p/'QC_VIDEO_TIKTOK.md';md.write_text(entry('123','123.mp4','caption 1'))
            context=attach(p,p/'123.mp4','s');self.assertEqual(context['caption'],'caption 1')
            a=core(p);before=read(p/'core_manifest.json')['core_revision'];transcript=(p/'TRANSCRIPT.md').read_bytes()
            md.write_text(entry('123','123.mp4','caption 2'));attach(p,p/'123.mp4','s');b=core(p)
            self.assertNotEqual(before,read(p/'core_manifest.json')['core_revision'])
            self.assertEqual((p/'TRANSCRIPT.md').read_bytes(),transcript)
            self.assertEqual(a['words'],b['words']);self.assertNotIn('speaker',b['words'][0]);self.assertNotIn('speaker',read(p/'llm_brief.json')['words'][0])
            self.assertNotIn('caption 2',(p/'TRANSCRIPT.md').read_text())
            self.assertIn(b['post_context']['id'],read(p/'core_manifest.json')['evidence_ids'])

    def test_project_uses_caption_as_separate_citable_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);md=p/'QC.md';caption='Caption riêng #demo';md.write_text(entry('123','123.mp4',caption));attach(p,p/'123.mp4','s',md);m=core(p)
            write(p/'schema.json',{'project_id':'general','schema_version':'1','fields':{'context':{'description':'post context','value_schema':{'type':'string'}}}})
            prompt=p/'prompt.md';prompt.write_text('Use source evidence.')
            request=prepare(p,p/'schema.json',prompt,p/'project');self.assertEqual(request['post_context']['caption'],caption);self.assertNotIn('speaker_evidence',request)
            self.assertEqual(set(request['brief']),{'shots','words','visuals','text_events'})
            response={k:request[k] for k in ('request_id','project_id','video_id','core_revision')}
            response['answers']={'context':{'status':'found','value':caption,'evidence_refs':[{'video_id':request['video_id'],'core_revision':request['core_revision'],'evidence_id':m['post_context']['id']}]}}
            accept(request,response)
            with self.assertRaises(ValueError):attach(p,p/'123.mp4','different')

    def test_no_caption_still_prepares_project_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);core(p);write(p/'schema.json',{'project_id':'general','schema_version':'1','fields':{'topic':{'description':'topic','value_schema':{'type':'string'}}}})
            prompt=p/'prompt.md';prompt.write_text('Use source evidence.')
            request=prepare(p,p/'schema.json',prompt,p/'project');self.assertEqual(request['post_context']['status'],'not_provided')
            self.assertEqual(request['brief']['words'][0]['text'],'lời nói')
