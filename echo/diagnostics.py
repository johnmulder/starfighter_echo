"""Opt-in, session-only flight timing and local Python error reports."""

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from traceback import walk_tb

from .version import VERSION


@dataclass
class Diagnostics:
    folder: Path
    active: bool = False
    frames: int = 0
    elapsed: float = 0
    longest: float = 0
    slow: int = 0
    status: str = ""

    def start(self) -> None:
        self.frames = self.slow = 0
        self.elapsed = self.longest = 0
        self.status = ""
        self.active = True

    def record(self, seconds: float) -> None:
        if self.active and seconds > 0:
            self.frames += 1
            self.elapsed += seconds
            self.longest = max(self.longest, seconds)
            self.slow += seconds > 0.05

    @property
    def fps(self) -> float:
        return round(self.frames / self.elapsed, 1) if self.elapsed else 0

    def stop(self, error: Exception | None = None) -> None:
        if not self.active:
            return
        self.active = False
        report: dict[str, object] = {
            "version": VERSION,
            "platform": sys.platform,
            "frames": self.frames,
            "seconds": round(self.elapsed, 3),
            "fps": self.fps,
            "longest_ms": round(1000 * self.longest, 1),
            "over_50_ms": self.slow,
        }
        name = "performance.json"
        if error is not None:
            name = "crash.json"
            kind = type(error)
            report["error"] = kind.__name__ if kind.__module__ == "builtins" else "Exception"
            # Tracebacks normally include paths, source and the exception message.
            stack = []
            for frame, line in walk_tb(error.__traceback__):
                module = frame.f_globals.get("__name__", "")
                if module.startswith("echo.") or module in ("run", "__main__"):
                    stack.append([module, line])
            report["stack"] = stack[-12:]
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=self.folder) as stage:
                path = Path(stage) / name
                path.write_text(json.dumps(report, indent=2), encoding="utf-8")
                path.replace(self.folder / name)
            self.status = f"Saved {name} on this device."
        except OSError:
            self.status = "Could not save diagnostics. Check space and folder permissions."
