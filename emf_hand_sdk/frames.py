"""Typed snapshots from EMF Hand CLI."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal

Side = Literal["left", "right"]
Hand = Literal["left", "right", "both"]
Unit = Literal["m", "mm"]
Receiver = Literal["S1", "S2", "S3", "S4", "S5", "S6"]
Vector3 = tuple[float, float, float]
Matrix3 = tuple[Vector3, Vector3, Vector3]

RECEIVERS: tuple[Receiver, ...] = ("S1", "S2", "S3", "S4", "S5", "S6")
SIDES: tuple[Side, Side] = ("left", "right")
SKELETON_NODE_NAMES = (
    "wrist", "thumb_metacarpal", "thumb_proximal", "thumb_distal", "thumb_tip",
    *(
        f"{finger}_{segment}"
        for finger in ("index", "middle", "ring", "pinky")
        for segment in ("proximal", "intermediate", "distal", "tip")
    ),
)
SKELETON_PARENTS = (-1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 0, 13, 14, 15, 0, 17, 18, 19)


def _receiver_index(channel: Receiver) -> int:
    try:
        return RECEIVERS.index(channel)
    except ValueError as error:
        raise ValueError(f"Expected a receiver between S1 and S6, got {channel!r}") from error


def _scale(unit: Unit) -> float:
    if unit == "m":
        return 1.0
    if unit == "mm":
        return 1000.0
    raise ValueError(f"Expected m or mm, got {unit!r}")


@dataclass(frozen=True, slots=True)
class SensorFrame:
    """The six physical receivers of one hand in its transmitter frame."""

    side: Side
    host_ns: int | None
    sequence: int | None
    mapping: tuple[str, ...]
    xyz_m: tuple[Vector3 | None, ...]
    coordinate_space = "transmitter"

    @property
    def fresh(self) -> bool:
        return self.host_ns is not None

    def relative_position(
        self,
        channel: Receiver,
        *,
        reference: Receiver | Literal["TX"] = "TX",
        unit: Unit = "m",
    ) -> Vector3 | None:
        """Return p(channel) minus p(reference), along the transmitter axes."""
        point = self.xyz_m[_receiver_index(channel)]
        origin = (0.0, 0.0, 0.0) if reference == "TX" else self.xyz_m[_receiver_index(reference)]
        factor = _scale(unit)
        if not self.fresh or point is None or origin is None:
            return None
        return (
            (point[0] - origin[0]) * factor,
            (point[1] - origin[1]) * factor,
            (point[2] - origin[2]) * factor,
        )


@dataclass(frozen=True, slots=True)
class SkeletonFrame:
    """The solved 21-node skeleton of one hand."""

    side: Side
    enabled: bool
    valid: bool
    status: str
    source_ns: int | None
    sequence: int | None
    points_m: tuple[Vector3, ...] | None
    input_hz: float | None
    solve_hz: float | None
    frame_age_ms: float | None
    position_rms_mm: float | None
    view_rotation: Matrix3 | None
    view_translation_m: Vector3 | None
    wrist_rotation_held: bool

    @property
    def coordinate_space(self) -> str:
        return "wrist_reference" if self.view_rotation is not None else "wrist"

    def position(self, name: str, *, unit: Unit = "m") -> Vector3 | None:
        try:
            index = SKELETON_NODE_NAMES.index(name)
        except ValueError as error:
            raise ValueError(f"Unknown skeleton node {name!r}") from error
        factor = _scale(unit)
        if not self.valid or self.points_m is None:
            return None
        x, y, z = self.points_m[index]
        return x * factor, y * factor, z * factor


def _nonnegative_int(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    raise ValueError("Expected a nonnegative integer or null")


def _number(value: object) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Expected a finite number")
    return float(value)


def _optional_number(value: object) -> float | None:
    return None if value is None else _number(value)


def _vector(value: object) -> Vector3:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError("Expected three position components")
    return _number(value[0]), _number(value[1]), _number(value[2])


def _flag(value: object) -> bool:
    if type(value) is not bool:
        raise ValueError("Expected a boolean")
    return value


def sensor_frame(row: dict) -> SensorFrame:
    if row.get("schema") != "emf.sensors.v1":
        raise ValueError("Expected an emf.sensors.v1 frame")
    if row["side"] not in SIDES or row["coordinate_space"] != "transmitter" or row["units"] != "m":
        raise ValueError("Expected a hand side and metre coordinates in the transmitter frame")
    mapping, values = row["mapping"], row["xyz"]
    if not isinstance(mapping, list) or len(mapping) != 6 or not all(isinstance(name, str) for name in mapping):
        raise ValueError("Expected six receiver assignments")
    if not isinstance(values, list) or len(values) != 6:
        raise ValueError("Expected positions for S1 through S6")
    stamp = _nonnegative_int(row["host_ns"])
    sequence = _nonnegative_int(row["sequence"])
    points = tuple(None if point is None else _vector(point) for point in values)
    if stamp is None and (any(point is not None for point in points) or sequence is not None):
        raise ValueError("A stale sensor frame must have null positions and sequence")
    return SensorFrame(row["side"], stamp, sequence, tuple(mapping), points)


def skeleton_frame(side: Side, row: dict | None) -> SkeletonFrame:
    if row is None:
        return SkeletonFrame(side, False, False, "No calibration", None, None, None,
                             None, None, None, None, None, None, False)
    values = row["points_m"]
    valid = _flag(row["valid"])
    points = None
    if valid:
        if not isinstance(values, list) or len(values) != len(SKELETON_NODE_NAMES):
            raise ValueError("Expected 21 skeleton nodes in a valid frame")
        points = tuple(_vector(point) for point in values)
    rotation, translation = row.get("view_rotation"), row.get("view_translation")
    matrix = None
    if rotation is not None:
        if not isinstance(rotation, list) or len(rotation) != 3:
            raise ValueError("Expected a 3×3 view rotation")
        matrix = _vector(rotation[0]), _vector(rotation[1]), _vector(rotation[2])
    if (matrix is None) != (translation is None):
        raise ValueError("The view rotation and translation must be supplied together")
    status = row["status"]
    if not isinstance(status, str):
        raise ValueError("Expected a skeleton tracking status")
    return SkeletonFrame(
        side=side,
        enabled=_flag(row["enabled"]),
        valid=valid,
        status=status,
        source_ns=_nonnegative_int(row["source_ns"]),
        sequence=_nonnegative_int(row["sequence"]),
        points_m=points,
        input_hz=_optional_number(row.get("input_hz")),
        solve_hz=_optional_number(row.get("solve_hz")),
        frame_age_ms=_optional_number(row.get("frame_age_ms")),
        position_rms_mm=_optional_number(row.get("position_rms_mm")),
        view_rotation=matrix,
        view_translation_m=None if translation is None else _vector(translation),
        wrist_rotation_held=_flag(row.get("wrist_rotation_held", False)),
    )
