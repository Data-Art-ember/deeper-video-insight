"""Parse the approved TikTok QC Markdown without changing caption characters."""
import re
from urllib.parse import unquote,urlparse


def sections(text):
    current=None;fence=None
    for line in text.split('\n'):
        marker=re.match(r'^\s{0,3}(`{3,}|~{3,})(.*)$',line.rstrip('\r'))
        if fence:
            if current is not None:current['lines'].append(line)
            if marker and marker[1][0]==fence[0] and len(marker[1])>=len(fence) and not marker[2].strip():fence=None
            continue
        if marker:
            fence=marker[1]
            if current is not None:current['lines'].append(line)
        elif re.match(r'^##\s+',line):
            if current is not None:yield current
            current={'header':line,'lines':[]}
        elif current is not None:current['lines'].append(line)
    if current is not None:yield current


def parse(path):
    text=path.read_bytes().decode('utf-8-sig');rows=[]
    for section in sections(text):
        lines=section['lines']
        header=re.match(r'^##\s+\d+\.\s+(\d+)\s*$',section['header'])
        if not header:continue
        metadata={};caption=None;status='not_obtained'
        # Only inspect metadata preceding Caption gốc, so caption text cannot supply metadata.
        caption_line=next((i for i,s in enumerate(lines) if s.rstrip('\r')=='Caption gốc:'),None)
        prefix=lines[:caption_line] if caption_line is not None else lines
        for line in prefix:
            if ':' in line:
                key,value=line.split(':',1);metadata[key]=value.strip()
        if caption_line is not None:
            start=caption_line+1
            while start<len(lines) and not lines[start].strip():start+=1
            opening=re.match(r'^\s{0,3}(`{3,}|~{3,})(?:text)?\s*$',lines[start]) if start<len(lines) else None
            if opening:
                token=opening[1];end=start+1
                while end<len(lines):
                    closing=re.match(r'^\s{0,3}('+re.escape(token[0])+r'{'+str(len(token))+r',})\s*$',lines[end])
                    if closing:break
                    end+=1
                if end<len(lines):caption='\n'.join(lines[start+1:end]);status='empty' if caption=='' else 'available'
                else:status='invalid_caption_block'
        file_match=re.search(r'\[[^\]]*\]\(([^\n]+?)\)',metadata.get('File',''))
        local_file=None
        if file_match:
            target=unquote(file_match[1].strip('<>'))
            if not urlparse(target).scheme:local_file=str((path.parent/target).resolve())
        rows.append({'post_id':header[1],'url':metadata.get('Link gốc'),'uploader':metadata.get('Kênh'),
            'posted_at':metadata.get('Ngày đăng'),'local_file':local_file,'caption':caption,'status':status})
    return rows


def select(rows,video,post_id=None):
    if post_id:
        found=[r for r in rows if r['post_id']==post_id];basis='explicit_post_id'
    else:
        exact=[r for r in rows if r['local_file']==str(video.resolve())]
        found=exact or [r for r in rows if r['post_id']==video.stem];basis='exact_file_path' if exact else 'exact_post_id_filename'
    return (found[0],basis) if len(found)==1 else (None,'ambiguous_match' if found else 'not_matched')
