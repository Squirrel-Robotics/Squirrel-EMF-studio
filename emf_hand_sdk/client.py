"""Read-only client for the versioned JSONL commands in EMF Hand CLI."""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator
import json
import math
from os import PathLike, environ, fspath
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Condition, Thread
from time import monotonic
from types import TracebackType
from typing import Generic, TypeVar

from .frames import Hand, SensorFrame, Side, SIDES, SkeletonFrame, sensor_frame, skeleton_frame

Frame = TypeVar("Frame", SensorFrame, SkeletonFrame)


class EMFStreamError(RuntimeError):
    """The CLI could not start, disconnected or returned an invalid frame."""


def _deadline(timeout: float | None) -> float | None:
    if timeout is None:
        return None
    if not math.isfinite(timeout) or timeout < 0:
        raise ValueError("Timeout must be finite and nonnegative")
    return monotonic() + timeout


class FrameStream(Iterator[Frame], Generic[Frame]):
    """Read ordered updates or keep only the newest unread frame per hand."""

    def __init__(
        self,
        command: list[str],
        decode: Callable[[dict], Iterable[Frame]],
        *,
        queue_size: int | None = None,
    ):
        if queue_size is not None and (type(queue_size) is not int or not 1 <= queue_size <= sys.maxsize):
            raise ValueError("queue_size must be a positive integer or None")
        self._condition = Condition()
        self._closed = False
        self._error: EMFStreamError | None = None
        self._latest: dict[Side, Frame] = {}
        self._unread: dict[Side, Frame] = {}
        self._queue: deque[Frame] | None = deque(maxlen=queue_size) if queue_size is not None else None
        self._dropped_frames = 0
        self._diagnostics: deque[str] = deque(maxlen=8)
        try:
            self._process = subprocess.Popen(
                command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                encoding="utf-8", errors="replace", bufsize=1,
            )
        except OSError as error:
            raise EMFStreamError(f"Unable to start the EMF CLI reader: {error}") from error
        assert self._process.stdout is not None and self._process.stderr is not None
        self._stdout, self._stderr = self._process.stdout, self._process.stderr
        self._stderr_thread = Thread(target=self._read_stderr, name="emf-stderr", daemon=True)
        self._stdout_thread = Thread(target=self._read_frames, args=(decode,), name="emf-frames", daemon=True)
        self._stderr_thread.start()
        self._stdout_thread.start()

    def _read_stderr(self) -> None:
        for line in self._stderr:
            if line.strip():
                self._diagnostics.append(line.strip()[-1024:])

    def _read_frames(self, decode: Callable[[dict], Iterable[Frame]]) -> None:
        previous: dict[Side, Frame] = {}
        try:
            for line in self._stdout:
                message = json.loads(line)
                if not isinstance(message, dict):
                    raise ValueError("Expected a JSON object")
                for frame in decode(message):
                    if previous.get(frame.side) == frame:
                        continue
                    previous[frame.side] = frame
                    with self._condition:
                        if self._closed:
                            return
                        self._latest[frame.side] = frame
                        if self._queue is None:
                            # Snapshot mode retains one unread update per side.
                            self._unread.pop(frame.side, None)
                            self._unread[frame.side] = frame
                        else:
                            # Keep draining the CLI even when the consumer falls behind.
                            # deque evicts the oldest unread update at capacity.
                            if len(self._queue) == self._queue.maxlen:
                                self._dropped_frames += 1
                            self._queue.append(frame)
                        self._condition.notify_all()
            code = self._process.wait()
            self._stderr_thread.join()
            detail = " ".join(self._diagnostics)
            message = f"EMF CLI stream ended (exit {code}). Keep the interactive EMF CLI open."
            if detail:
                message += " " + detail
            error = EMFStreamError(message)
        except (KeyError, TypeError, ValueError, OverflowError, OSError) as cause:
            error = EMFStreamError(f"Invalid EMF CLI stream: {cause}")
        with self._condition:
            if not self._closed:
                self._error = error
                self._latest.clear()
                self._condition.notify_all()

    @property
    def pending_frames(self) -> int:
        """Number of unread updates across the selected hands."""
        with self._condition:
            return len(self._unread) if self._queue is None else len(self._queue)

    @property
    def dropped_frames(self) -> int:
        """Cumulative unread updates evicted by this reader's bounded queue."""
        with self._condition:
            return self._dropped_frames

    def latest(self, side: Side) -> Frame | None:
        """Return the latest snapshot for one hand without waiting or consuming an update."""
        if side not in SIDES:
            raise ValueError("Choose left or right")
        with self._condition:
            return self._latest.get(side)

    def read(self, *, timeout: float | None = None) -> Frame | None:
        """Wait for an unread update, or return None after closing this reader."""
        deadline = _deadline(timeout)
        with self._condition:
            while not self._closed:
                if self._queue:
                    return self._queue.popleft()
                if self._unread:
                    return self._unread.pop(next(iter(self._unread)))
                if self._error is not None:
                    raise self._error
                remaining = None if deadline is None else deadline - monotonic()
                if remaining is not None and remaining <= 0:
                    raise TimeoutError("No EMF frame update before the timeout")
                self._condition.wait(remaining)
        return None

    def __next__(self) -> Frame:
        frame = self.read()
        if frame is None:
            raise StopIteration
        return frame

    def close(self) -> None:
        """Stop this reader process and release its pipes."""
        with self._condition:
            if self._closed:
                return
            self._closed = True
            self._latest.clear()
            self._unread.clear()
            if self._queue is not None:
                self._queue.clear()
            self._condition.notify_all()
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
        self._stdout_thread.join()
        self._stderr_thread.join()
        self._stdout.close()
        self._stderr.close()

    def __enter__(self) -> FrameStream[Frame]:
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None,
    ) -> None:
        self.close()


class EMFClient:
    """Open receiver and skeleton readers without taking ownership of USB."""

    def __init__(self, executable: str | PathLike[str] | None = None):
        if executable is None:
            local_script = Path.cwd() / "emf.py"
            executable = environ.get("EMF_EXECUTABLE") or shutil.which("emf") or (
                local_script if local_script.is_file() else Path.cwd() / "emf"
            )
        self.executable = fspath(executable)
        if isinstance(executable, PathLike) or "/" in self.executable or "\\" in self.executable:
            self.executable = str(Path(self.executable).expanduser().resolve())
        launcher = Path(self.executable)
        if launcher.suffix.lower() == ".cmd" and launcher.with_suffix(".py").is_file():
            self.executable = str(launcher.with_suffix(".py").resolve())

    def _command(self, kind: str, hand: Hand) -> list[str]:
        if hand not in (*SIDES, "both"):
            raise ValueError("Choose left, right or both")
        launcher = [self.executable]
        if Path(self.executable).suffix.lower() == ".py":
            bundled_python = Path(self.executable).parent / "python" / "python.exe"
            interpreter = str(bundled_python) if sys.platform == "win32" and bundled_python.is_file() else sys.executable
            launcher = [interpreter, "-s", "-X", "utf8", self.executable]
        return [*launcher, "stream", "--type", kind, "--hand", hand]

    def sensors(self, hand: Hand = "both", *, queue_size: int | None = 512) -> FrameStream[SensorFrame]:
        """Queue sensor updates in arrival order, dropping the oldest on overflow.

        The capacity is shared by both hands. Use queue_size=None to retain
        just the most recent unread update per hand, as in SDK v0.1.
        """
        def decode(row: dict) -> Iterable[SensorFrame]:
            frame = sensor_frame(row)
            if hand == "both" or frame.side == hand:
                yield frame

        return FrameStream(self._command("sensors", hand), decode, queue_size=queue_size)

    def skeletons(self, hand: Hand = "both") -> FrameStream[SkeletonFrame]:
        def decode(row: dict) -> Iterable[SkeletonFrame]:
            if row.get("schema") != "emf.live_hands.v1" or not isinstance(row.get("hands"), dict):
                raise ValueError("Expected an emf.live_hands.v1 frame")
            for side in SIDES if hand == "both" else (hand,):
                yield skeleton_frame(side, row["hands"].get(side))

        return FrameStream(self._command("skeleton", hand), decode)

    def get_sensor_frame(self, side: Side, *, timeout: float | None = 2.0) -> SensorFrame:
        """Read one fresh snapshot from a selected hand."""
        if side not in SIDES:
            raise ValueError("Choose left or right")
        deadline = _deadline(timeout)
        with self.sensors(side, queue_size=None) as stream:
            while True:
                remaining = None if deadline is None else max(0.0, deadline - monotonic())
                frame = stream.read(timeout=remaining)
                if frame is not None and frame.fresh and any(point is not None for point in frame.xyz_m):
                    return frame
                if deadline is not None and monotonic() >= deadline:
                    raise TimeoutError(f"No fresh {side} receiver positions before the timeout")
