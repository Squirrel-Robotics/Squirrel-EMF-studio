import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import unittest

from emf_hand_sdk import EMFClient, EMFStreamError, SKELETON_NODE_NAMES, SKELETON_PARENTS


def sensor(side, stamp=123, **fields):
    row = {"schema": "emf.sensors.v1", "side": side, "coordinate_space": "transmitter",
           "units": "m", "host_ns": str(stamp) if stamp is not None else None,
           "sequence": stamp,
           "mapping": ["thumb", "disabled", "ring", "index", "pinky", "middle"],
           "xyz": [[.01, -.02, .03], [.03, 0, -.01], None, [.05, .02, -.01], None, [0, 0, 0]]
           if stamp is not None else [None] * 6}
    return {**row, **fields}


def emit(row):
    return f"print({json.dumps(row)!r}, flush=True)\n"


class SDKTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.executable = Path(directory.name) / ("emf.py" if sys.platform == "win32" else "emf")
        self.client = EMFClient(self.executable)

    def launch_script(self, content):
        self.executable.write_text(f"#!{sys.executable}\nimport sys, time\n" + content, encoding="utf-8")
        self.executable.chmod(0o755)

    def test_python_launcher_with_spaces(self):
        self.executable = self.executable.with_name("portable release.py")
        self.launch_script(emit(sensor("left")) + "time.sleep(5)\n")
        frame = EMFClient(self.executable).get_sensor_frame("left", timeout=3)
        self.assertEqual(frame.sequence, 123)

    def test_get_fresh_frame_and_signed_offsets(self):
        self.launch_script(
            "assert sys.argv[1:] == ['stream', '--type', 'sensors', '--hand', 'left']\n"
            + emit(sensor("left", None)) + "time.sleep(.02)\n" + emit(sensor("left"))
            + "time.sleep(5)\n"
        )
        frame = self.client.get_sensor_frame("left", timeout=1)
        self.assertTrue(frame.fresh)
        self.assertEqual(frame.host_ns, 123)
        self.assertEqual(frame.relative_position("S1", unit="mm"), (10, -20, 30))
        self.assertEqual(frame.mapping[1], "disabled")
        self.assertEqual(frame.relative_position("S2"), (.03, 0, -.01))
        for value, expected in zip(frame.relative_position("S4", reference="S2", unit="mm"), (20, 20, 0)):
            self.assertAlmostEqual(value, expected)
        self.assertIsNone(frame.relative_position("S4", reference="S3"))
        self.assertEqual(frame.relative_position("S6"), (0., 0., 0.))
        with self.assertRaises(ValueError):
            frame.relative_position("S7")

    def test_stream_retains_latest_update_per_side_and_preserves_stale_status(self):
        self.launch_script(
            emit(sensor("left", 1)) + emit(sensor("right", 2)) + emit(sensor("left", 3))
            + emit(sensor("right", None)) + "time.sleep(5)\n"
        )
        with self.client.sensors() as stream:
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                right = stream.latest("right")
                if right is not None and not right.fresh:
                    break
                time.sleep(.005)
            else:
                self.fail("No stale update")
            left, right = stream.read(timeout=0), stream.read(timeout=0)
            self.assertEqual((left.side, left.sequence), ("left", 3))
            self.assertEqual((right.side, right.fresh), ("right", False))
            self.assertIsNone(right.relative_position("S1"))
            with self.assertRaises(TimeoutError):
                stream.read(timeout=.01)
        self.assertIsNone(stream.latest("left"))
        self.assertIsNone(stream.read())

    def test_skeleton_stream_retains_topology_and_applied_view_transform(self):
        hand = {"valid": True, "enabled": True, "status": "Tracking", "source_ns": 789, "sequence": 42,
                "points_m": [[i / 1000, 0, 0] for i in range(21)], "position_rms_mm": 2.15,
                "view_rotation": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "view_translation": [.01, 0, 0],
                "wrist_rotation_held": True}
        message = {"schema": "emf.live_hands.v1", "hands": {"left": hand, "right": None}}
        self.launch_script(emit(message) + "time.sleep(5)\n")
        with self.client.skeletons() as stream:
            first = stream.read(timeout=1)
            second = stream.read(timeout=1)
        self.assertEqual(first.coordinate_space, "wrist_reference")
        self.assertAlmostEqual(first.position("index_tip", unit="mm")[0], 8.0)
        self.assertEqual(first.view_translation_m, (.01, 0, 0))
        self.assertTrue(first.wrist_rotation_held)
        self.assertEqual(SKELETON_NODE_NAMES[SKELETON_PARENTS[8]], "index_distal")
        self.assertFalse(second.valid)
        self.assertEqual(second.status, "No calibration")

    def test_child_failures_include_diagnostics(self):
        self.launch_script("print('service unavailable', file=sys.stderr, flush=True)\nsys.exit(7)\n")
        with self.client.sensors("left") as stream:
            with self.assertRaisesRegex(EMFStreamError, "exit 7.*service unavailable"):
                stream.read(timeout=1)

    def test_rejects_incompatible_coordinate_space(self):
        self.launch_script(emit(sensor("left", coordinate_space="wrist")) + "time.sleep(5)\n")
        with self.client.sensors("left") as stream:
            with self.assertRaisesRegex(EMFStreamError, "transmitter"):
                stream.read(timeout=1)
