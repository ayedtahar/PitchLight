"""Download the detection models published by Roboflow (github.com/roboflow/sports)."""
import sys
from pathlib import Path

import gdown

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pitchlight.video import MODELS  # noqa: E402

FILES = {
    "players.pt": "17PXFNlx-jI7VjVo_vQnB1sONjRyvoB-q",
    "pitch.pt": "1Ma5Kt86tgpdjCTKfum79YMgNnSjcoOyf",
}
MODELS.mkdir(parents=True, exist_ok=True)
for name, file_id in FILES.items():
    if not (MODELS / name).exists():
        gdown.download(id=file_id, output=str(MODELS / name))
