"""Readable, chronological ASR transcript without speaker inference or rewriting."""
from .io import jsonl

LEGACY_FIELDS={'speaker','model_speaker','speaker_candidates','assignment_status','overlap',
               'uncertainty_reasons','turn_coverage_fraction','speaker_turn_ids'}


def clean_word(word):
    return {k:v for k,v in word.items() if k not in LEGACY_FIELDS}


def export_transcript(folder,words):
    segments=[]
    for w in sorted(words,key=lambda r:(r['start'],r['end'])):
        if segments and w['start']-segments[-1]['end']<=1.2 and w['end']-segments[-1]['start']<=15:
            s=segments[-1];s['text']+=' '+w['text'];s['end']=max(s['end'],w['end']);s['word_ids'].append(w['id'])
        else:
            segments.append({'id':f'transcript_{len(segments):06}','type':'transcript','start':w['start'],
                'end':w['end'],'text':w['text'],'word_ids':[w['id']],'source':'local_asr'})
    jsonl(folder/'transcript.jsonl',segments)
    lines=['# Lời thoại video','', '> Lời ASR local, giữ nguyên từ và mốc thời gian; chưa nghe rà toàn bộ. Chia đoạn để dễ đọc, không suy luận người nói.','']
    for s in segments:lines.extend([f"## {s['start']:.2f}–{s['end']:.2f} giây",'',s['text'],''])
    (folder/'TRANSCRIPT.md').write_text('\n'.join(lines),encoding='utf-8')
    return segments
