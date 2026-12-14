"""Compact, evidence-addressable input for analysis agents."""
from .io import write


def pick(row, keys):
    return {key:row[key] for key in keys if key in row}


def word_brief(word):
    return pick(word,('id','start','end','text','shot_ids'))


def export_brief(folder, master):
    brief={
        'shots':[pick(s,('id','start','end')) for s in master['shots']],
        'words':[word_brief(w) for w in master['words']],
        'visuals':[dict(pick(v,('id','shot_id','start','end','description','evidence_scope','frame_ids')),
                        ocr=[pick(t,('text','time')) for t in v.get('ocr',[])]) for v in master['visuals']],
        'text_events':[pick(t,('id','start','end','text','timing_status','timing_uncertainty_seconds','bbox','role','first_seen','last_seen','start_boundary_status','end_boundary_status','end_boundary_interval'))
                       for t in master['text_events']]}
    if 'narrative' in master:
        brief['narrative']=master['narrative']
    write(folder/'llm_brief.json',brief,compact=True)
    return brief
