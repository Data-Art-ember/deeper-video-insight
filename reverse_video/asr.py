"""Local asr adapter."""
from pathlib import Path
from .paths import ROOT, SEPARATOR, ASR

def load_model():
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
    processor = AutoProcessor.from_pretrained(str(ASR), local_files_only=True)
    # CPU is the conservative compatibility choice for the newly released model on M2.
    model = AutoModelForSpeechSeq2Seq.from_pretrained(str(ASR), local_files_only=True, dtype=torch.float32).eval()
    return processor, model


def transcribe(audio, language, loader=load_model):
    import torch
    processor, model = loader()
    inputs = processor.apply_transcription_request(str(audio), language=language)
    with torch.inference_mode():
        output = model.generate(**inputs, return_alignment_logits=True)
    text = processor.decode(output.sequences, skip_special_tokens=True)
    aligned = processor.align_word_timestamps(text, output.alignment_logits, inputs['attention_mask'],
                                             language=language, audio_chunk_index=inputs['audio_chunk_index'])
    words = [{'id': f'word_{i:06}', 'type': 'word', 'start': float(w['timestamp'][0]),
             'end': float(w['timestamp'][1]), 'text': w['text']}
            for i, w in enumerate(aligned[0]['chunks'])]


    return {'model': 'CohereLabs/cohere-transcribe-2.0', 'raw_transcripts': text,
            'alignment': aligned, 'words': words}
