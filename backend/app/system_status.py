"""Read-only local system metrics for the JARVIS dashboard."""
import csv
import platform
import shutil
import subprocess
from pathlib import Path

import psutil


def _gpu_status() -> dict | None:
    """Read NVIDIA metrics using a fixed, read-only command; never accepts user input."""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        rows = list(csv.reader(result.stdout.splitlines(), skipinitialspace=True))
        if not rows or len(rows[0]) < 4:
            return None
        name, utilization, memory_used, memory_total = [value.strip() for value in rows[0][:4]]
        return {
            "name": name,
            "utilization_percent": int(utilization),
            "memory_used_mb": int(memory_used),
            "memory_total_mb": int(memory_total),
        }
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def _gb(value: int) -> float:
    return round(value / (1024 ** 3), 1)


def get_system_status() -> dict:
    memory = psutil.virtual_memory()
    disk_root = Path.home().anchor or str(Path.home())
    disk = shutil.disk_usage(disk_root)
    return {
        "platform": f"{platform.system()} {platform.release()}",
        "processor": platform.processor() or "Ukjent prosessor",
        "logical_cpus": psutil.cpu_count(logical=True) or 0,
        "cpu_percent": round(psutil.cpu_percent(interval=0.15), 1),
        "memory": {
            "total_gb": _gb(memory.total),
            "used_gb": _gb(memory.total - memory.available),
            "percent": round(memory.percent, 1),
        },
        "disk": {
            "total_gb": _gb(disk.total),
            "free_gb": _gb(disk.free),
            "percent": round((disk.used / disk.total) * 100, 1) if disk.total else 0,
        },
        "gpu": _gpu_status(),
    }
