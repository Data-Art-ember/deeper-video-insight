"""Validate a chat review exchange, transport-independent for future API use."""
from jsonschema import Draft202012Validator
from .io import read
from .paths import ROOT


def validate_request(request,manifest):
    Draft202012Validator(read(ROOT/'contracts/chat_review.schema.json')).validate(request)
    if request['source_sha256']!=manifest['source_sha256'] or request['core_revision']!=manifest['core_revision']:
        raise ValueError('Chat request belongs to another core')
    if not set(request['evidence_refs'])<=set(manifest['evidence_ids']):
        raise ValueError('Unknown chat request evidence')
    Draft202012Validator.check_schema(request['response_schema'])


def validate_response(request,response):
    for key in ('request_id','source_sha256','core_revision'):
        if request[key]!=response.get(key):raise ValueError('Chat response identity mismatch')
    Draft202012Validator(request['response_schema']).validate(response.get('result'))
    return response['result']
