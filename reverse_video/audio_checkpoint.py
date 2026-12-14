"""Retire only the registered original16k.wav after verified export."""
from .cache import file_digest, key, valid, save
from .io import read, write
from .runtime import model_inputs
from . import audio_qc


def inputs(video, language, wav_hash):
    return dict(extraction=key('extract_audio', {'source': file_digest(video)}),
                asr=key('asr_original', model_inputs('asr', wav_hash, ('--language', language))),
                qc=file_digest(audio_qc.__file__))


def restore(folder, video, language):
    path = folder/'audio_checkpoint.json'
    if not path.exists() or (folder/'original16k.wav').exists():
        return
    try:
        data = read(path)
        identity = inputs(video, language, data['wav_sha256'])
        if not valid(folder/'audio_checkpoint.cache.json',path,key('audio_checkpoint',identity)):
            return
        raw = folder/'asr_original.json'
        if not valid(folder/'asr_original.cache.json',raw,identity['asr']):
            return
        if file_digest(raw) != data['asr_sha256']:
            return
        words = read(raw)['words']
        qc = data['status']['original_qc']
    except (ValueError, KeyError, TypeError, OSError):
        return
    write(folder/'words.json',words,compact=True)
    write(folder/'asr_original_qc.json',qc)
    write(folder/'audio_qc.json',data['status'])
    return data['status']


def retire(folder, video, language):
    wav = folder/'original16k.wav'
    if not wav.is_file() or wav.is_symlink() or not video.is_file() or video.samefile(wav):
        return False
    raw = folder/'asr_original.json'
    try:
        sha = file_digest(wav)
        identity = inputs(video,language,sha)
        receipt = folder/'extract_audio.cache.json'
        if read(receipt)['artifacts'] != {str(wav): sha}:
            return False
        if not valid(receipt,folder/'audio_extraction.json',identity['extraction']):
            return False
        if not valid(folder/'asr_original.cache.json',raw,identity['asr']):
            return False
        status = read(folder/'audio_qc.json')
        qc = status['original_qc']
        if (status['policy']!='never' or status['selected']!='original' or
                qc['alignment_errors'] or qc['unaligned_count'] or qc!=read(folder/'asr_original_qc.json')):
            return False
        bundle = read(raw)
        master = read(folder/'master_video.json')
        words = bundle['words']
        if not words and any(s.strip() for s in bundle['raw_transcripts']):
            return False
        if (words!=read(folder/'words.json') or master['metadata']['source_sha256']!=file_digest(video)
                or [(w['text'],w['start'],w['end']) for w in words] !=
                   [(w['text'],w['start'],w['end']) for w in master['words']]):
            return False
    except (KeyError,ValueError,TypeError,OSError):
        return False
    path = folder/'audio_checkpoint.json'
    write(path,dict(wav_sha256=sha,asr_sha256=file_digest(raw),status=status),compact=True)
    save(folder/'audio_checkpoint.cache.json',path,key('audio_checkpoint',identity))
    if valid(folder/'audio_checkpoint.cache.json',path,key('audio_checkpoint',identity)) and file_digest(wav)==sha:
        wav.unlink()
        return True
    return False
