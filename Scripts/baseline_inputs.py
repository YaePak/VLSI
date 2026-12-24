"""Retrieve the original EDAC_HAMMING verification inputs from local Git history."""
import csv
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile

# Immutable Git blobs at 1e93c245e9488c0107263c8c8cca4e6bd2c379c9. The Hsiao model uses different parity equations.
_MODEL = "92b55a0bff74b83d68a4285ea344b1064cbee536"
_VECTORS = "1e5eccff08c69f16f2be98dfee1e5815f313da1b"


def _blob(oid):
    try:
        return subprocess.check_output(
            ["git", "--no-replace-objects", "cat-file", "blob", oid],
            cwd=Path(__file__).resolve().parent, stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeError(
            "Historical Spectre verification requires Git and a full clone "
            "including commit 1e93c24. See Scripts/README.md."
        ) from exc


def vectors():
    return list(csv.DictReader(io.StringIO(_blob(_VECTORS).decode("utf-8-sig"))))


def model():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "edac_baseline.py"
        path.write_bytes(_blob(_MODEL))
        spec = importlib.util.spec_from_file_location("edac_baseline", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
