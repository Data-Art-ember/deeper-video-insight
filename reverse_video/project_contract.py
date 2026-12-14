"""Prepare chat/API-neutral project requests and validate reviewed answers; no LLM calls."""
import argparse
from pathlib import Path
from jsonschema import Draft202012Validator
from .io import read,write,jsonl
from .cache import digest,file_digest
from .paths import ROOT
from .post_context import load as load_post_context
from .brief import word_brief

STATUSES={'found','not_observed_in_reviewed_evidence','not_processed','uncertain','not_applicable'}


def prepare(core,schema_path,prompt_path,out,*,reviewed=None):
    schema=read(schema_path)
    Draft202012Validator(read(ROOT/'contracts/project.schema.json')).validate(schema)
    for field in schema['fields'].values():Draft202012Validator.check_schema(field['value_schema'])
    manifest=read(core/'core_manifest.json')
    if not manifest.get('source_sha256'):raise ValueError('Project requires source-bound core')
    prompt=prompt_path.read_text(encoding='utf-8')
    brief=read(core/'llm_brief.json');brief['words']=[word_brief(w) for w in brief.get('words',[])]
    context=load_post_context(core,manifest['source_sha256'])
    if context.get('id') and context['id'] not in manifest['evidence_ids']:raise ValueError('Re-export core after changing caption context')
    request={'contract_version':'project-1','project_id':schema['project_id'],
      'schema_version':schema['schema_version'],'schema':schema,'prompt':prompt,
      'prompt_sha256':file_digest(prompt_path),'source_sha256':manifest['source_sha256'],
      'video_id':manifest['video_id'],'core_revision':manifest['core_revision'],
      'core_manifest':manifest,'brief':brief,
      'post_context':context,
      'analysis_scope':manifest.get('coverage',{}),
      'evidence_policy':'Uninspected visual-only fields must be not_processed/uncertain, never absent. Transcript may answer text-supported fields without screenshots.',
      'backend':'chat',
      'status':'awaiting_response'}
    if reviewed is not None:
        # A reviewed project needs timed passages, not the local paths of every thumbnail.
        brief['narrative'].pop('images',None)
        brief['transcript']=reviewed['transcript']
        brief['evidence_seconds']=reviewed['evidence_seconds']
        request['backend']='external_review'
        request['post_id']=reviewed['video_id']
    request['request_id']=digest(request)
    out.mkdir(parents=True,exist_ok=True)
    archive=out/'requests';archive.mkdir(exist_ok=True)
    write(archive/(request['request_id']+'.json'),request)
    write(out/'request.json',request)
    return request


def accept(request,response):
    for key in ('request_id','project_id','video_id','core_revision'):
        if response.get(key)!=request[key]:raise ValueError(f'Wrong response {key}')
    fields=request['schema']['fields']
    if set(response.get('answers',{}))!=set(fields):raise ValueError('Project fields differ from schema')
    ids=set(request['core_manifest']['evidence_ids'])
    for name,answer in response['answers'].items():
        status=answer.get('status')
        if status not in STATUSES:raise ValueError('Unknown field status')
        if status=='found':
            Draft202012Validator(fields[name]['value_schema']).validate(answer.get('value'))
            if not answer.get('evidence_refs'):raise ValueError('Found answer requires evidence')
        elif answer.get('value') is not None:raise ValueError('Non-found answer must use null value')
        for ref in answer.get('evidence_refs',[]):
            if ref.get('video_id')!=request['video_id'] or ref.get('core_revision')!=request['core_revision'] or ref.get('evidence_id') not in ids:
                raise ValueError('Unknown or cross-source evidence')
    return dict(response,status='validated_chat_result',prompt_sha256=request['prompt_sha256'],
                schema_version=request['schema_version'],validation_note='Structural/evidence checks, not semantic accuracy certification.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--core',type=Path,required=True)
    p.add_argument('--schema',type=Path,required=True);p.add_argument('--prompt',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--response',type=Path)
    a=p.parse_args();request=prepare(a.core,a.schema,a.prompt,a.out)
    if a.response:
        result=accept(request,read(a.response))
        write(a.out/'project_result.json',result)
        write(a.out/(request['request_id']+'.result.json'),result)
        jsonl(a.out/'project_results.jsonl',[result])
    print(a.out/'request.json')


if __name__=='__main__':main()
