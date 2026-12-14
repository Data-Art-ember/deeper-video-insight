"""FFmpeg extraction and frame evidence."""
from fractions import Fraction
import json
from .io import command


def probe(video, include_frames=True):
    info = json.loads(command('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video))
    stream = next(s for s in info['streams'] if s['codec_type'] == 'video')
    frames = json.loads(command('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                'frame=best_effort_timestamp_time', '-of', 'json', video))['frames'] if include_frames else []
    times = [float(f['best_effort_timestamp_time']) for f in frames]
    if times:
        offset = times[0]
        times = [t-offset for t in times]
    result = { 'duration': float(info['format']['duration']), 'fps': float(Fraction(stream['avg_frame_rate'])),
            'width': stream['width'], 'height': stream['height'],
            'has_audio': any(s['codec_type'] == 'audio' for s in info['streams']), 'probe': info}
    if include_frames:result['frame_timestamps']=times
    return result


def audio(video, path):
    command('ffmpeg', '-v', 'error', '-y', '-i', video, '-vn', '-ar', '44100', '-ac', '2', path)


def mono(source, target):
    command('ffmpeg', '-v', 'error', '-y', '-i', source, '-ar', '16000', '-ac', '1', target)

