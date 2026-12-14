"""Track witnessed text regions; never treat unsampled time as confirmed visibility."""
import unicodedata


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC',text).split())


def iou(a,b):
    area=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-area
    return area/union if union else 0


def track(observations,frames,duration,max_gap=1.1):
    lookup={f['id']:f for f in frames};tracks=[];active=[]
    for obs in sorted(observations,key=lambda o:lookup[o['frame_id']]['frame_index']):
        f=lookup[obs['frame_id']];time=f['time'];matched=set()
        for item in obs['items']:
            text=normalized(item['text'])
            candidates=[t for t in active if t['id'] not in matched and t['text']==text
                        and t['role']==item.get('role','unclassified') and time-t['last_seen']<=max_gap and iou(t['bbox'],item['bbox'])>=.4]
            if candidates:
                t=max(candidates,key=lambda t:iou(t['bbox'],item['bbox']))
                if time-t['last_seen']>0.21:t['unverified_gaps'].append([t['last_seen'],time])
                t['last_seen']=time;t['end']=min(duration,f['frame_end']);t['bbox']=item['bbox']
            else:
                t={'id':f'text_track_{len(tracks):06}','type':'text','start':time,'end':min(duration,f['frame_end']),
                   'first_seen':time,'last_seen':time,'text':text,'raw_texts':[], 'bbox':item['bbox'],
                   'role':item.get('role','unclassified'),'evidence_frames':[],'unverified_gaps':[],
                   'timing_status':'observed_samples_with_unverified_intervals',
                   'start_boundary_status':'not_refined','end_boundary_status':'not_refined'}
                tracks.append(t);active.append(t)
            matched.add(t['id'])
            if item['text'] not in t['raw_texts']:t['raw_texts'].append(item['text'])
            t['evidence_frames'].append({'frame_id':f['id'],'frame_index':f['frame_index'],'time':time,'path':f['path'],'bbox':item['bbox']})
        # An absence only closes tracks within a region the reviewer actually checked.
        for t in list(active):
            if t['id'] in matched:continue
            box=t['bbox']
            unreadable=any(iou(box,r)>0 for r in obs.get('unreadable_regions',[]))
            checked=not unreadable and any(r[0]<=box[0] and r[1]<=box[1] and r[2]>=box[2] and r[3]>=box[3] for r in obs.get('checked_regions',[]))
            if checked:
                t['end_boundary_status']='bracketed_by_reviewed_absence'
                t['end_boundary_interval']=[t['last_seen'],time]
                active.remove(t)
            elif time-t['last_seen']>max_gap:active.remove(t)
    return tracks
