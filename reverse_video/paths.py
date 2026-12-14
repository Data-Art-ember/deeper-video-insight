"""Local model adapters; each is executed in a separate process."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEPARATOR = 'model_bs_roformer_ep_317_sdr_12.9755.ckpt'
ASR = ROOT / 'models/cohere-full'

