# Squirrel EMF SDK for Python

The `emf-hand-sdk` package reads receiver positions and solved skeletons from a running EMF Hand CLI session. The v0.1 release requires Python 3.10 or later. Use the same wheel on Windows, Linux and macOS.

## Connect to a running CLI

Check [Releases](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases) for available downloads. Follow the [setup guide](README.md) to install the Python package, start the CLI and enable USB acquisition. The client launches a local stream reader for each subscription.

Pass the launcher path to `EMFClient`. This example assumes you started Python in the extracted CLI folder.

```python
import os
from emf_hand_sdk import EMFClient, EMFStreamError, RECEIVERS

client = EMFClient("./emf.cmd" if os.name == "nt" else "./emf")
```

From another folder, pass the absolute path to the launcher. You can also set `EMF_EXECUTABLE` to that path and use `EMFClient()`. On Windows, `emf.cmd` uses the bundled interpreter. On Linux and macOS, the `emf` launcher requires CPython 3.12 even when your own application uses another supported Python version.

## Read one hand

`get_sensor_frame` accepts `"left"` or `"right"`. It waits for a fresh frame with at least one measured position. The default timeout is two seconds.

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

## Subscribe to both hands

Open one subscription and reuse it for continuous reads. Both `sensors` and `skeletons` accept `"left"`, `"right"` or `"both"`. The default is `"both"`.

```python
with client.sensors("both") as stream:
    frame = stream.read(timeout=3)
    if frame is not None and frame.fresh:
        print(frame.side, frame.host_ns, frame.xyz_m)

    left = stream.latest("left")
    if left is not None and left.fresh:
        print(left.relative_position("S1"))
```

`read` waits for the next unread update. `latest(side)` returns immediately and can return `None`. Left and right update independently. A slow consumer receives the newest unread frame per hand and can miss intermediate samples.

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
