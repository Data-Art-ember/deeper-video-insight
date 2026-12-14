"""ASR alignment diagnostics; energy alone never proves masked speech."""
import numpy as np
import soundfile as sf


def assess(bundle, audio):
    aligned = bundle['alignment']
    if isinstance(aligned, dict):
        aligned = [aligned]
    missing = [w for r in aligned for w in r.get('unaligned_words', [])]
    errors = [r['alignment_error'] for r in aligned if r.get('alignment_error')]
    total = len(bundle['words']) + len(missing)
    ratio = len(missing) / max(total, 1)
    wave, rate = sf.read(audio, dtype='float32', always_2d=True)
    mono = wave.mean(axis=1)
    rms = float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0
    duration = len(mono) / rate
    gaps, cursor = [], 0
    for word in sorted(bundle['words'], key=lambda w: w['start']):
        if word['start'] - cursor > 3:
            gaps.append((cursor, word['start']))
        cursor = max(cursor, word['end'])
    if duration - cursor > 3:
        gaps.append((cursor, duration))
    flags = []
    for start, end in gaps:
        part = mono[int(start*rate):int(min(end,duration)*rate)]
        energy = float(np.sqrt(np.mean(part ** 2))) if len(part) else 0
        if energy > max(0.01, rms * 0.7):
            flags.append({'start': start, 'end': min(end,duration), 'rms': energy,
                          'reason': 'energy_without_transcript_not_proof_of_speech'})
    retry = len(missing) >= 3 and (ratio > 0.08 or bool(errors))
    return {'unaligned_count': len(missing), 'unaligned_ratio': ratio,
            'alignment_errors': errors, 'energetic_gaps_for_review': flags,
            'separation_retry': retry,
            'retry_reason': 'multiple_unaligned_words' if retry else None,
            'threshold_note': 'Heuristic 8%, minimum 3 words; not an ASR confidence score.'}


def prefer_retry(original, retry):
    """Conservative selection; lower alignment loss is not proof of higher word accuracy."""
    oq, rq = original['qc'], retry['qc']
    return (rq['unaligned_ratio'] < oq['unaligned_ratio']
            and rq['unaligned_count'] < oq['unaligned_count']
            and len(retry['words']) >= len(original['words']) * 0.9
            and not rq['alignment_errors'])
