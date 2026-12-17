"""Financial Contagion & Systemic Risk Engine Backend Package."""

import sys
from pathlib import Path

# Ensure backend directory is in sys.path so 'app.*' imports work seamlessly from any CWD
_backend_dir = str(Path(__file__).resolve().parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
