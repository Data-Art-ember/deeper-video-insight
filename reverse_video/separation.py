"""Local separation adapter."""
from pathlib import Path
from .paths import ROOT, SEPARATOR, ASR

def separate(audio, folder):
    from audio_separator.separator import Separator
    engine = Separator(output_dir=str(folder), model_file_dir=str(ROOT / 'models/separator'),
                       output_format='WAV', output_single_stem='Vocals')
    engine.load_model(model_filename=SEPARATOR)
    paths = engine.separate(str(audio))
    if len(paths) != 1:
        raise RuntimeError(f'Expected one vocal stem, got {paths}')
    path = Path(paths[0])
    return str(path if path.is_absolute() else folder / path)

