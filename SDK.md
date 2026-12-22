# Squirrel EMF SDK for Python

The `emf-hand-sdk` package reads receiver positions and solved skeletons from a running EMF Hand CLI session. Version 0.1.1 requires Python 3.10 or later. Use the same wheel on Windows, Linux and macOS.

## Connect to a running CLI

Check [Releases](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases) for available downloads. Follow the [setup guide](README.md) to install the Python package, start the CLI and enable USB acquisition. The client launches a local stream reader for each subscription.

For continuous sensor capture, update both the CLI and the SDK to v0.1.1. The v0.1 CLI sends periodic snapshots. Installing the new wheel alone cannot recover samples that the older CLI never sent.

Pass the launcher path to `EMFClient`. This example assumes you started Python in the extracted CLI folder.

```python
import os
from emf_hand_sdk import EMFClient, EMFStreamError, RECEIVERS

client = EMFClient("./emf.cmd" if os.name == "nt" else "./emf")
```

From another folder, pass the absolute path to the launcher. You can also set `EMF_EXECUTABLE` to that path and use `EMFClient()`. On Windows, `emf.cmd` uses the bundled interpreter. On Linux and macOS, the `emf` launcher requires CPython 3.12 even when your own application uses another supported Python version.

## Read one hand

`get_sensor_frame` accepts `"left"` or `"right"`. It waits for a fresh frame with at least one measured position. The default timeout is two seconds. Use it for a single reading. Each call opens and closes a reader.

```python
try:
    frame = client.get_sensor_frame("left", timeout=3)
    for channel in RECEIVERS:
        print(channel, frame.relative_position(channel, unit="mm"))
    print("S4 relative to S2", frame.relative_position("S4", reference="S2"))
except TimeoutError:
    print("Check the selected hand and USB acquisition.")
except EMFStreamError as error:
    print(error)
```

- `frame.xyz_m` and `frame.mapping` follow physical receiver order S1 through S6. Check the mapping before associating a receiver with a finger.
- Each hand has its own transmitter origin, `TX`. Positions default to metres. Pass `unit="mm"` for millimetres.
- `relative_position("S4", reference="S2")` computes S4 minus S2 in the same frame along the transmitter's XYZ axes. The result is `None` if either position is unavailable.

## Read sensors continuously

Open one subscription and reuse it. Both `sensors` and `skeletons` accept `"left"`, `"right"` or `"both"`. The default is `"both"`.

This example counts fresh updates over five seconds. It prints one summary so that terminal output does not slow down the read loop.

```python
from time import perf_counter

with client.sensors("left") as stream:
    frame = stream.read(timeout=3)
    while frame is not None and not frame.fresh:
        frame = stream.read(timeout=3)
    start = perf_counter()
    count = 0
    while perf_counter() - start < 5:
        frame = stream.read(timeout=2)
        if frame is None:
            break
        if frame.fresh:
            count += 1
    elapsed = perf_counter() - start
    print(f"{count / elapsed:.1f} Hz", "SDK drops", stream.dropped_frames)
```

### Queue behavior

`client.sensors(hand, queue_size=512)` buffers up to 512 distinct updates in arrival order across the selected hands. `read()` and iteration consume the oldest unread update. The queue includes changes in freshness. Check `frame.fresh` before using the positions. Repeated identical updates from the same hand are skipped.

- `stream.pending_frames` counts updates waiting for the application to read.
- `stream.dropped_frames` counts unread updates discarded when the SDK queue was full. Each new update then replaces the oldest. The count starts at zero per subscription and remains available after close.
- To absorb longer bursts, pass a larger positive integer as `queue_size`. Keep processing or storage off the read loop if the backlog grows continuously.
- Track `frame.sequence` separately for each hand to detect gaps. A gap can also occur before the SDK receives the data. The drop counter measures only local queue overflow. The actual rate depends on the connected gloves, the CLI and the application.

### Get the latest position

```python
with client.sensors("both", queue_size=None) as stream:
    frame = stream.read(timeout=3)
    if frame is not None and frame.fresh:
        print(frame.side, frame.host_ns, frame.xyz_m)

    left = stream.latest("left")
    if left is not None and left.fresh:
        print(left.relative_position("S1"))
```

`latest(side)` returns immediately without consuming a queued update. It can return `None`. Left and right update independently. Use `queue_size=None` for the v0.1 snapshot behavior where only the newest unread update for each hand is retained. Intermediate updates in this mode do not count as queue overflows. Skeleton subscriptions and single-frame reads keep this low-latency behavior.

## Read a skeleton

Complete [calibration](CALIBRATION.md) and open **Live CLI** for the selected hand. The example prints the first valid index fingertip position and then closes the reader.

```python
with client.skeletons("left") as stream:
    for frame in stream:
        if frame.valid:
            print(frame.coordinate_space, frame.position("index_tip", unit="mm"))
            break
```

`frame.points_m` follows `SKELETON_NODE_NAMES`. `SKELETON_PARENTS` gives the parent index of each node. The wrist is the root at index 0. `frame.coordinate_space` is `"wrist"` or `"wrist_reference"`. In the latter case the points already include `view_rotation` and `view_translation_m`. Apply no additional wrist transform.

## Errors and shutdown

| Condition | What to check |
| --- | --- |
| `TimeoutError` | Check the selected side and USB acquisition in **USB & Positions**. For a skeleton, check **Live CLI**. |
| `EMFStreamError` | Check the launcher path, that the interactive CLI is still running and that the SDK and CLI use compatible [stream formats](STREAMS.md). |
| `frame.valid` is false | Read `frame.status` and check the hand's calibration before using the skeleton. |

Exiting a `with` block closes that reader. USB acquisition remains under the interactive CLI's control. See the [example reader](examples/read_stream.py) for a continuous subscription.
