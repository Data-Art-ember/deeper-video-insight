"""Live terminal view of a batch. Run with python -m reverse_video.monitor OUTPUT."""
import argparse
import sys
import time
from pathlib import Path
from .io import read

LABELS={'interrupted':'Đã dừng','survey':'Tạo ảnh tổng quan','moments':'Soi chuyển động','pending':'Chờ rà nội dung','queued':'Chờ chạy','running':'Đang xử lý','probe':'Đọc video','extract_audio':'Tách âm thanh',
        'asr_original':'Chép lời','awaiting_transcript_review':'Chờ đọc transcript',
        'awaiting_visual_review':'Chờ đọc ảnh','reviewed_requested_samples':'Đã rà ảnh yêu cầu',
        'sufficient':'Đủ bằng chứng','uncertain':'Chưa thể kết luận','failed':'Lỗi'}

LABELS.update(pending_mentions='Chờ xác định thương hiệu',products='Chọn ảnh nhãn hàng',products_pending='Chờ rà nhãn và bao bì')

def render(root):
    status=root/'batch_status.json'
    if not status.exists():return 'Đang chờ batch bắt đầu…'
    rows=read(status)['videos'];finished=0;lines=[]
    for row in rows:
        folder=root/row.get('video_id','');stage=row['status']
        state=folder/'run_status.json'
        if stage=='running' and (folder/'active_stage.json').exists():
            stage=read(folder/'active_stage.json')['stage']
        elif stage in ('complete','awaiting_agent_review') and state.exists():
            detail=read(state)
            stage=detail.get('agent_review') or detail['local_analysis']
            if stage=='transcript_reviewed':stage=detail.get('analysis_decision') or stage
            stage=detail.get('narrative',stage)
            if stage!='pending' and detail.get('products')=='pending':stage='products_pending'
            elif stage!='pending' and detail.get('products')=='pending_mentions':stage='pending_mentions'
            elif stage=='sufficient' and detail.get('products')=='uncertain':stage='uncertain'
        if stage.startswith('products_') and stage!='products_pending':stage='products'
        finished+=stage in ('sufficient','reviewed_requested_samples')
        name=row.get('source') or folder.name
        n=len(read(folder/'sampling.json')['ocr_frames']) if row.get('video_id') and (folder/'sampling.json').exists() else 0
        if stage in ('pending','sufficient','uncertain','products_pending','pending_mentions') and state.exists():
            n+=read(state).get('image_count',0)
        lines.append(f'{name}  |  {LABELS.get(stage,stage)}  |  {n} ảnh')
    return f'{len(rows)} video · Đã rà nội dung: {finished} · Còn lại: {len(rows)-finished}\n'+'\n'.join(lines)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    try:
        while True:
            print(('\033[2J\033[H' if sys.stdout.isatty() and not args.once else '')+render(args.root),flush=True)
            if args.once:return
            time.sleep(2)
    except KeyboardInterrupt:pass

if __name__=='__main__':main()
