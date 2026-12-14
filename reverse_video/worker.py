"""One model per process to release memory between stages."""
import argparse
from pathlib import Path
from . import models
from .io import write

p = argparse.ArgumentParser()
p.add_argument('stage', choices=['separate', 'asr'])
p.add_argument('input', type=Path)
p.add_argument('output', type=Path)
p.add_argument('--language', default='vi')
a = p.parse_args()
if a.stage == 'separate':
    result = models.separate(a.input, a.output.parent)
else:
    result = models.transcribe(a.input, a.language)
write(a.output, result)

import resource
import sys
print({'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)})
