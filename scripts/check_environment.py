"""Read-only, offline P00 environment inspection; no packages are installed."""
import importlib.metadata as metadata
import json
import os
import platform
import shutil
import sys
from pathlib import Path

REQUIREMENTS = {"numpy": (1, 26, 3), "Pillow": (10, 0, 13), "scikit-learn": (1, 4, 2), "joblib": (1, 3, 2), "threadpoolctl": (3, 1, 4), "fastapi": (0, 115, 1), "uvicorn": (0, 30, 1), "starlette": (0, 46, 1)}

def inspect():
    packages = {}
    for name, (major, minor, upper) in REQUIREMENTS.items():
        try:
            version = metadata.version(name)
            # Package versions can have suffixes; packaging is not a bootstrap dependency.
            from re import match
            parsed = match(r"^(\d+)\.(\d+)", version)
            compatible = bool(parsed and (major, minor) <= tuple(map(int, parsed.groups())) and int(parsed.group(1)) < upper)
            packages[name] = {"version": version, "compatible": compatible}
        except metadata.PackageNotFoundError:
            packages[name] = {"version": None, "compatible": False}
    root = Path(__file__).resolve().parents[1]
    return {"python": platform.python_version(), "python_compatible": sys.version_info >= (3, 11),
            "platform": platform.platform(), "logical_cpus": os.cpu_count(),
            "disk_free_bytes": shutil.disk_usage(root).free, "packages": packages,
            "network_checked": False, "gpu_checked": False}

def main():
    report = inspect()
    print(json.dumps(report, indent=2))
    return 0 if report["python_compatible"] and all(p["compatible"] for p in report["packages"].values()) else 1

if __name__ == "__main__":
    sys.exit(main())
