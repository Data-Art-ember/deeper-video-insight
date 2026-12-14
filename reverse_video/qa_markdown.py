"""Render the offline Q&A index without opening videos or loading ASR."""
from pathlib import Path
from urllib.parse import quote

AUDIO={'relevant':'Liên quan nội dung','unrelated':'Không dùng lời để xác định chủ đề',
       'mixed':'Chỉ một phần lời liên quan','no_transcript':'Máy không chép được lời',
       'uncertain':'Chưa rõ mức liên quan'}
CONF={'confirmed':'Có bằng chứng','possible':'Có thể','unknown':'Chưa xác định'}
KIND={'overlay':'Chữ trên hình','visual':'Hình ảnh','interpretation':'Nhận xét'}


def publish(root, rows):
    lines=['# Tra cứu nội dung video','',
           'Các mốc tính bằng giây. Ảnh chỉ đại diện cho những thời điểm đã xem. '
           'Lời máy chép có thể sai tên riêng.','']
    for row in rows:
        run=quote(row['run'])
        name=str(row['video_id'])
        if row.get('url','') and row['url'].startswith('https://www.tiktok.com/@'):
            name=f"[{row['url'].split('/')[3]} · {name}]({row['url']})"
        lines.extend([f"## {name}",'',row.get('summary') or 'Chờ rà nội dung.','',
                      f"[Lời chép]({run}/TRANSCRIPT.md) · [Bảng ảnh]({run}/survey.jpg) · [Dữ liệu]({run}/qa.json)",''])
        if row['caption'] is not None:
            lines.extend(['**Mô tả bài đăng**','']+['> '+s for s in row['caption'].splitlines()]+[''])
        def refs(x):
            return ', '.join('bài đăng' if k=='caption' else
                             f"{row['evidence_seconds'][k][0]:.2f} s" for k in x['refs'])
        a=row.get('analysis')
        if a:
            lines.extend(['**Lời trong video** · '+AUDIO[a['audio_role']],''])
            for e in a['entities']:
                lines.extend([f"**{e['name']}** · {CONF[e['confidence']]} · {refs(e)}",
                              '',e['role'].rstrip('.')+'. '+(e.get('packaging') or ''),''])
            for o in a['observations']:
                lines.extend([f"{KIND[o['kind']]} · {refs(o)} — {o['text']}",''])
            if a.get('limitations'):
                lines.extend(['**Điểm cần lưu ý**','',a['limitations'],''])
        else:
            lines.extend(['Chưa có phần tách vai trò và mức chắc chắn.',''])
        if 'mentions' in row:
            lines.extend(['### Thương hiệu được nhắc đến',''])
            tones={'positive':'Tích cực','negative':'Tiêu cực','neutral':'Trung tính',None:'Chưa đủ căn cứ'}
            roles={'review':'Nhận xét','comparison':'So sánh','promotion':'Giới thiệu','reference':'Nhắc tới',
                   'example':'Ví dụ','used_together':'Dùng kèm'}
            for m in row['mentions']['items']:
                lines.extend([f"**{m['brand']}** · {roles[m['role']]} · {refs(m)}",'',
                              f"{m['subject']} · {tones[m['sentiment']]}. {m['reason']}",''])
            if not row['mentions']['items']:
                lines.extend(['Chưa xác nhận lượt nhắc nào trong phần đã xem.',''])
            if row['mentions']['limitations'] and row['mentions']['limitations']!=(a or {}).get('limitations'):
                lines.extend([row['mentions']['limitations'],''])
        product=row.get('products')
        if product and product['status'] in ('pending_mentions','skipped'):
            lines.extend(['Đợi rà lượt nhắc thương hiệu.' if product['status']=='pending_mentions'
                          else 'Đã đủ thông tin, không cần rà sâu sản phẩm.',''])
        elif product:
            lines.extend([f"### V6 · [Rà nhãn và bao bì]({run}/product_request.json)",'',
                          product.get('summary','Đang chờ đọc nhãn.'),''])
            def image_link(ref):
                name=ref.rsplit('_',1)[0]
                filename=product.get('image_files',{}).get(name,name+'.jpg')
                return f"{run}/{quote(filename,safe='')}"
            for entity in product.get('entities',[]):
                times=', '.join(f"[{product['evidence_seconds'][k][0]:.3f} s]({image_link(k)})"
                                for k in entity['refs'])
                lines.extend([f"**{entity['name']}** · {CONF[entity['confidence']]} · {times}",'',
                              (roles.get(entity['role'],entity['role']) if 'mentions' in row else entity['role'])+' · '+(entity.get('packaging') or ''),''])
            lines.extend([product.get('limitations',''),''])
        if row['beats']:
            lines.extend(['### Mạch nội dung',''])
            for b in row['beats']:
                lines.extend([f"**{b['start']:.2f}–{b['end']:.2f} s** · {b['text']}",''])
    path=Path(root)/'QA.md'
    temp=path.with_suffix('.md.tmp')
    temp.write_text('\n'.join(lines),encoding='utf-8')
    temp.replace(path)
