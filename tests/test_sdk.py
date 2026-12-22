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

    def wait_for_sequence(self, stream, side, sequence):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            frame = stream.latest(side)
            if frame is not None and frame.sequence == sequence:
                return frame
            time.sleep(.005)
        self.fail(f"Timed out waiting for {side} frame {sequence}")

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

    def test_snapshot_mode_preserves_latest_update_per_side_and_stale_status(self):
        self.launch_script(
            emit(sensor("left", 1)) + emit(sensor("right", 2)) + emit(sensor("left", 3))
            + emit(sensor("right", None)) + "time.sleep(5)\n"
        )
        with self.client.sensors(queue_size=None) as stream:
            self.wait_for_sequence(stream, "right", None)
            self.assertEqual(stream.pending_frames, 2)
            self.assertEqual(stream.dropped_frames, 0)
            left, right = stream.read(timeout=0), stream.read(timeout=0)
            self.assertEqual((left.side, left.sequence), ("left", 3))
            self.assertEqual((right.side, right.fresh), ("right", False))
            self.assertIsNone(right.relative_position("S1"))
            with self.assertRaises(TimeoutError):
                stream.read(timeout=.01)
        self.assertIsNone(stream.latest("left"))
        self.assertIsNone(stream.read())

    def test_fifo_keeps_interleaved_hands_and_stale_updates_in_arrival_order(self):
        self.launch_script(
            emit(sensor("left", 1)) + emit(sensor("right", 1)) + emit(sensor("left", 2))
            + emit(sensor("right", None)) + emit(sensor("left", 2))  # Same frame, not a new sample.
            + emit(sensor("right", 2)) + "time.sleep(5)\n"
        )
        with self.client.sensors() as stream:
            self.wait_for_sequence(stream, "right", 2)
            self.assertEqual(stream.latest("left").sequence, 2)
            self.assertEqual(stream.pending_frames, 5)
            frames = [stream.read(timeout=0) for _ in range(5)]
            self.assertEqual([(f.side, f.sequence) for f in frames],
                             [("left", 1), ("right", 1), ("left", 2), ("right", None), ("right", 2)])
            self.assertFalse(frames[3].fresh)
            self.assertEqual(stream.latest("left"), frames[2])
            self.assertEqual(stream.pending_frames, 0)
            self.assertEqual(stream.dropped_frames, 0)
            with self.assertRaises(TimeoutError):
                stream.read(timeout=0)

    def test_default_queue_absorbs_a_burst_then_evicts_only_the_oldest(self):
        self.launch_script(
            "import json\n"
            f"row = {sensor('left')!r}\n"
            "for seq in range(530):\n"
            "    row.update(sequence=seq, host_ns=str(seq))\n"
            "    print(json.dumps(row), flush=True)\n"
            "time.sleep(5)\n"
        )
        with self.client.sensors("left") as stream:
            self.wait_for_sequence(stream, "left", 529)
            self.assertEqual(stream.pending_frames, 512)
            self.assertEqual(stream.dropped_frames, 18)
            self.assertEqual([next(stream).sequence for _ in range(512)], list(range(18, 530)))
            self.assertEqual(stream.pending_frames, 0)
        self.assertEqual(stream.dropped_frames, 18)

    def test_custom_capacity_shared_across_hands_and_close_discards_backlog(self):
        self.launch_script(
            emit(sensor("left", 1)) + emit(sensor("right", 2)) + emit(sensor("left", 3))
            + emit(sensor("left", 4)) + "time.sleep(5)\n"
        )
        with self.client.sensors(queue_size=2) as stream:
            self.wait_for_sequence(stream, "left", 4)
            self.assertEqual(stream.pending_frames, 2)
            self.assertEqual(stream.dropped_frames, 2)
            self.assertEqual(stream.latest("right").sequence, 2)
            self.assertEqual(next(stream).sequence, 3)
        self.assertEqual(stream.pending_frames, 0)
        self.assertIsNone(stream.read())
        self.assertIsNone(stream.latest("right"))

    def test_fifo_drains_before_reporting_a_cli_exit(self):
        self.launch_script(emit(sensor("right", 9)) + emit(sensor("left", 5)) + emit(sensor("left", 6)))
        with self.client.sensors("left") as stream:
            self.assertEqual(stream.read(timeout=3).sequence, 5)
            self.assertEqual(stream.read(timeout=3).sequence, 6)
            with self.assertRaisesRegex(EMFStreamError, "exit 0"):
                stream.read(timeout=3)
            self.assertEqual(stream.dropped_frames, 0)

    def test_invalid_queue_size_is_rejected_before_launch(self):
        for size in (0, -1, 1.5, True, "2", sys.maxsize + 1):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "queue_size"):
                self.client.sensors("left", queue_size=size)

    def test_skeletons_still_keep_only_the_latest_update_for_each_hand(self):
        def pose(seq):
            hand = {"valid": True, "enabled": True, "status": "Tracking", "source_ns": seq,
                    "sequence": seq, "points_m": [[0, 0, 0]] * 21}
            return {"schema": "emf.live_hands.v1", "hands": {"left": hand, "right": None}}

        self.launch_script(emit(pose(1)) + emit(pose(2)) + "time.sleep(5)\n")
        with self.client.skeletons("left") as stream:
            self.wait_for_sequence(stream, "left", 2)
            self.assertEqual(stream.pending_frames, 1)
            self.assertEqual(next(stream).sequence, 2)
            self.assertEqual(stream.dropped_frames, 0)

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
