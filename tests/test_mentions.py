import unittest
from pathlib import Path
from unittest.mock import patch
from reverse_video.mentions import validate,products,check_target
from reverse_video.io import read
from reverse_video.paths import ROOT
from jsonschema import Draft202012Validator


class MentionsTest(unittest.TestCase):
    def setUp(self):
        self.m=dict(brand='Example',role='review',subject='advertising',basis='overlay',
                    refs=['survey_0'],sentiment='negative',reason='Criticises ads',focus=None)

    def test_sources(self):
        def check(**changes):
            validate(dict(items=[dict(self.m,**changes)],limitations=''),{'survey_0':[], 'transcript_0':[]},None)
        check()
        check(basis='contextual',refs=['survey_0','transcript_0'])
        for change in [dict(basis='voice'),dict(basis='caption',refs=['caption']),dict(role='incidental'),
                       dict(basis='contextual'),dict(refs=['survey_9']),dict(focus=' ')]:
            with self.assertRaises(ValueError): check(**change)

    def test_skip_and_scope(self):
        with patch('reverse_video.product_review.review') as generate:
            for items in [[],[self.m]]:
                result=products(None,None,None,dict(mentions=dict(items=items)),None)
                self.assertEqual(result['status'],'skipped')
            generate.assert_not_called()
        targets={'m1':dict(brand='A',focus='cream',role='review')}
        check_target(dict(brand='A',target='m1'),targets)
        for item in [dict(brand='B',target='m1'),dict(brand='A',target='m0')]:
            with self.assertRaises(ValueError): check_target(item,targets)

    def test_conditional_schema(self):
        schema=read(ROOT/'examples/video_review/schema.json')
        check=Draft202012Validator(schema['fields']['comparison']['value_schema'])
        for answer,names,ok in [('Yes',['A','B'],True),('No',[],True),('Yes',['A','A'],False),
                                ('No',['B'],False),('Yes',['B'],False)]:
            self.assertEqual(check.is_valid(dict(has_comparison=answer,compared_methods=names)),ok)
