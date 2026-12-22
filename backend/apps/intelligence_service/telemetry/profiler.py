# backend/apps/intelligence_service/telemetry/profiler.py
import os
import resource
import time
from contextlib import contextmanager
from typing import Dict, Any, Iterator

try:
    import psutil
    _PROCESS = psutil.Process(os.getpid())
except ImportError:  # pragma: no cover
    psutil = None
    _PROCESS = None


class StageProfiler:
    """Mide latencia (ms), RAM RSS (MB), delta de RAM y CPU% por ejecución."""

    def __init__(self) -> None:
        self.t_start = time.perf_counter()
        self.ram_start_mb = self._read_ram_mb()
        self.cpu_time_start = self._read_cpu_time_s()
        self.stages_ms: Dict[str, float] = {}
        self.meta: Dict[str, Any] = {}

    @staticmethod
    def _read_ram_mb() -> float:
        if _PROCESS is not None:
            try:
                return _PROCESS.memory_info().rss / (1024 * 1024)
            except Exception:
                pass
        # Fallback Linux (/proc/self/status -> VmRSS)
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        kb = float(line.split()[1])
                        return kb / 1024.0
        except Exception:
            pass
        # Fallback POSIX (en Linux ru_maxrss viene en KB)
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0

    @staticmethod
    def _read_cpu_time_s() -> float:
        if _PROCESS is not None:
            try:
                ct = _PROCESS.cpu_times()
                return float(ct.user + ct.system)
            except Exception:
                pass
        ru = resource.getrusage(resource.RUSAGE_SELF)
        return float(ru.ru_utime + ru.ru_stime)

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        t0 = time.perf_counter()
        try:
            yield
        finally:
            self.stages_ms[name] = round((time.perf_counter() - t0) * 1000.0, 2)

    def finalize(self) -> Dict[str, Any]:
        wall_s = max(time.perf_counter() - self.t_start, 1e-6)
        total_ms = round(wall_s * 1000.0, 2)
        ram_end_mb = self._read_ram_mb()
        cpu_delta_s = max(0.0, self._read_cpu_time_s() - self.cpu_time_start)
        cpu_pct = round(min(100.0 * (os.cpu_count() or 1), (cpu_delta_s / wall_s) * 100.0), 2)
        return {
            "total_latency_ms": total_ms,
            "stage_timings_ms": self.stages_ms,
            "ram_rss_mb": round(ram_end_mb, 2),
            "ram_delta_mb": round(ram_end_mb - self.ram_start_mb, 2),
            "cpu_percent": cpu_pct,
            "meta": self.meta,
        }