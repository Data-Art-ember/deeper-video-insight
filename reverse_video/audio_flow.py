"""Original-audio-first workflow with an optional separation retry."""
from pathlib import Path
from . import media
from .audio_qc import assess, prefer_retry
from .io import write
from .cache import file_digest


def process(video, folder, language, policy, runner):
    original = folder/'original16k.wav'
    if policy == 'never':
        from .audio_checkpoint import restore
        saved = restore(folder, video, language)
        if saved is not None:
            return saved
    runner.run('extract_audio',folder/'audio_extraction.json',
        lambda: (media.mono(video,original) or {'path':str(original)}),
        inputs={'source':file_digest(video)})
    base = runner.model('asr_original','asr',original,folder/'asr_original.json','--language',language)
    base['qc'] = assess(base,original)
    write(folder/'asr_original_qc.json',base['qc'])
    chosen, source, selection = base, original, 'original'
    if policy == 'always' or (policy == 'auto' and base['qc']['separation_retry']):
        raw = folder/'audio44k.wav'
        if not raw.exists():
            runner.run('extract_separator_audio',folder/'separator_extraction.json',
                       lambda: (media.audio(video,raw) or {'path':str(raw)}))
        vocals = Path(runner.model('separation','separate',raw,folder/'vocals_path.json'))
        clean = folder/'separated16k.wav'
        if not clean.exists():
            media.mono(vocals,clean)
        retry = runner.model('asr_separated','asr',clean,folder/'asr_separated.json','--language',language)
        retry['qc'] = assess(retry,clean)
        write(folder/'asr_separated_qc.json',retry['qc'])
        if prefer_retry(base,retry):
            chosen, source, selection = retry, clean, 'separated_alignment_improved'
    write(folder/'words.json',chosen['words'])
    status = {'selected':selection, 'policy':policy,'original_qc':base['qc'],
              'retry_attempted':(folder/'asr_separated.json').exists(),
              'selection_note':'Retry only replaces original on lower alignment loss with no major word-count drop. Accuracy still needs review.'}
    write(folder/'audio_qc.json',status)

    return status
