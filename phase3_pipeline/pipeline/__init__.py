"""Beat-grid rhythm and lyric-section analysis. No mood prediction."""

import os as _os

__version__ = "1.0.0"

# Since the 2026-12-08 reorganisation this package lives at phase3_pipeline/pipeline. The stage
# modules whose source digests key the per-song stage caches (see runner.Runner.stage) were kept
# byte-identical so existing caches stay valid; two of them (lyrics.py, backends/yourmt3.py) still
# launch helpers as `python -m pipeline.<module>`. Child processes inherit this PYTHONPATH entry so
# that name resolves to this same folder.
_PHASE_DIR = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if _PHASE_DIR not in _os.environ.get("PYTHONPATH", "").split(_os.pathsep):
    _os.environ["PYTHONPATH"] = _os.pathsep.join(p for p in (_PHASE_DIR, _os.environ.get("PYTHONPATH")) if p)
