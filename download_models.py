"""Fetch the pinned ASR by default. Separation weights are optional."""
import argparse
from reverse_video.cache import file_digest
from reverse_video.paths import ROOT, ASR, SEPARATOR

REPO='CohereLabs/cohere-transcribe-2.0'
REVISION='48365bd792a8542f8a833ee468c261106a9dc80d'
WEIGHT_SHA='fa297096a0ca09110b7d21c89a8987ed5e8bfbd377809221dd45f0da11319e30'
FILES=['chat_template.jinja','config.json','generation_config.json','model.safetensors',
       'processor_config.json','special_tokens_map.json','tokenizer.json','tokenizer_config.json',
       'alignment_tokenizer/tokenizer.json','alignment_tokenizer/tokenizer_config.json']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--with-separator',action='store_true')
    parser.add_argument('--check-only',action='store_true',help='Offline check without downloads')
    args=parser.parse_args()
    if not args.check_only:
        from huggingface_hub import snapshot_download
        snapshot_download(REPO,revision=REVISION,local_dir=ASR,allow_patterns=FILES)
    for name in FILES:
        if not (ASR/name).is_file():raise SystemExit('Missing model file: '+name)
    if file_digest(ASR/'model.safetensors')!=WEIGHT_SHA:
        raise SystemExit('Unexpected Cohere weight checksum. Check the revision.')
    print('Cohere weights verified',REVISION)
    if args.with_separator:
        folder=ROOT/'models/separator'
        if not args.check_only:
            from audio_separator.separator import Separator
            Separator(model_file_dir=str(folder)).download_model_files(SEPARATOR)
        for f in [folder/SEPARATOR,(folder/SEPARATOR).with_suffix('.yaml')]:
            if not f.is_file():raise SystemExit('Missing separator file: '+str(f))
        print('BS-RoFormer files present')


if __name__=='__main__':main()
