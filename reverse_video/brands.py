"""Validate agent-reviewed brand identity and evidence, without guessing brand names."""
from .reviews import load_lines


def collect(folder, master, review_path):
    source_sha=master['metadata'].get('source_sha256')
    lookup={r['id']:(kind,r) for kind,key in [('voice','words'),('text','text_events'),('visual','visuals')]
            for r in master[key]}
    records=load_lines(review_path)
    seen=set();result=[]
    for record in records:
        if not source_sha or record.get('source_sha256')!=source_sha:
            raise ValueError('Brand review needs the exact source_sha256')
        name=record.get('name')
        if not isinstance(name,str) or not name.strip() or name.casefold() in seen:
            raise ValueError('Brand names must be nonempty and unique')
        seen.add(name.casefold())
        if record.get('role') not in ('promoted','mentioned','uncertain'):
            raise ValueError('Unknown brand role')
        if not record.get('reviewer') or not record.get('role_basis') or not record.get('evidence'):
            raise ValueError('Brand review requires reviewer, role_basis and evidence')
        evidence=[]
        for entry in record['evidence']:
            ref=entry.get('ref_id')
            if ref not in lookup:
                raise ValueError(f'Unknown brand evidence ID: {ref}')
            kind,row=lookup[ref]
            if entry.get('modality')!=kind:
                raise ValueError('Evidence modality does not match source')
            quote=entry.get('quote')
            content=row.get('text',row.get('description',''))
            if not isinstance(quote,str) or not quote or quote not in content:
                raise ValueError('Brand evidence quote must occur exactly in its source')
            if entry.get('identity_status') not in ('confirmed','possible_reference'):
                raise ValueError('Evidence identity needs confirmed or possible_reference')
            evidence.append(dict(entry,start=row['start'],end=row['end'],
                timing_status=row.get('timing_status','source_interval_or_sample_not_continuous_visibility')))
        confirmed=any(e['identity_status']=='confirmed' for e in evidence)
        if record['role']=='promoted' and not confirmed:
            raise ValueError('Promoted brand requires confirmed identity evidence')
        result.append({'id':f'brand_{len(result):04}','name':name.strip(),
                       'identity_status':'confirmed' if confirmed else 'candidate',
                       'role':record['role'],'role_basis':record['role_basis'],
                       'reviewer':record['reviewer'],'evidence':evidence})
    return {'source_sha256':source_sha,'input_coverage':dict(master['status']),'status':('reviewed_with_detections' if result else 'reviewed_no_brands')
            if review_path else 'awaiting_agent_review',
            'scope':'Review of supplied voice, sampled text and visual evidence; not exhaustive visibility tracking.',
            'brands':result}
