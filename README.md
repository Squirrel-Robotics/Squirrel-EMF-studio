# Squirrel EMF Studio v0.1.5 · CLI and Python SDK v0.1.1

Use the Python client to read six receiver positions per glove or track a calibrated hand as a 21-point skeleton. The client subscribes to EMF Hand CLI on the same computer. The CLI manages USB acquisition and calibration.

For continuous capture at up to 120 Hz per glove, install **both CLI v0.1.1 and SDK v0.1.1**. Enable all incoming frames, open one [sensor subscription](SDK.md#read-sensors-continuously), and consume it continuously. The actual rate depends on the device and host. The 21-point skeleton has a separate solve rate.

## Windows Studio v0.1.5

[Pair a glove and switch to wireless tracking](CALIBRATION.md#pair-a-glove-with-dongle52). Use **设备绑定** to read each glove ID over USB and check the receiver's saved IDs. Complete calibration over USB. Once Live Hands shows wired tracking data, choose the wireless receiver next to **Start**.

Studio automatically saves each validated hand in the **AutoSave** subfolder of your download directory. Use **双手标定 → 读取标定文件** to choose a recent save or open a local `.cal` file. **Input filter** offers **Raw**, **Responsive** and **Smooth**. Studio remembers your choice per calibration.

In **串口调试 → 传感器点**, use **显示分界面** to see the boundary between the finger and wrist sensors. Select **侧看分界** for a side view. On gloves with the standard mounting, Studio now checks for reversed sensor positions from the first serial frame, before calibration.

**Live Hands** now wakes up as pose frames arrive and uses accelerated hand kinematics. **Input / Solve Hz** shows incoming sensor frames and completed skeleton solves per second. The FPS counter measures display refresh. Actual solve rates depend on the computer and motion. [Check the sensor positions and tracking rate](CALIBRATION.md#check-sensor-position-correction).

## Downloads

For live Python data, download the CLI for your platform and the Python wheel. For a desktop calibration interface on Windows, use Studio.

| Download | Platform | SHA-256 |
| --- | --- | --- |
| [Squirrel EMF Studio v0.1.5](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.5/Squirrel-EMF-Studio-v0.1.5-Setup-x64.exe) | Windows 10 or 11 x64 | [Verify](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.5/Squirrel-EMF-Studio-v0.1.5-Setup-x64.exe.sha256) |
| [EMF Hand CLI v0.1.1](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-windows-x86_64.zip) | Windows x64 | [Verify](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-windows-x86_64.zip.sha256) |
| [EMF Hand CLI v0.1.1](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-linux-x86_64.tar.gz) | Ubuntu 24.04 x86_64 | [Verify](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-linux-x86_64.tar.gz.sha256) |
| [EMF Hand CLI v0.1.1](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-macos-arm64.tar.gz) | macOS on Apple Silicon | [Verify](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf-hand-cli-v0.1.1-macos-arm64.tar.gz.sha256) |
| [Squirrel EMF SDK v0.1.1](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf_hand_sdk-0.1.1-py3-none-any.whl) | Python 3.10+ on all three platforms | [Verify](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/download/v0.1.1/emf_hand_sdk-0.1.1-py3-none-any.whl.sha256) |

[Latest release](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/latest) · [v0.1.5 release notes](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/tag/v0.1.5) · [All releases](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases) · [Python API](SDK.md) · [Calibration guide](CALIBRATION.md) · [Data streams](STREAMS.md)

The source archive contains the Python client, examples, tests and documentation. The applications use generic hand dimensions as a starting point. Calibrate your gloves before tracking a skeleton. Back up existing calibrations as `.cal` files and extract the CLI into a new folder to avoid mixing versions.

## Install the Python client

From the root of this source checkout, run the following in your Python environment.

```sh
python -m pip install .
```

If you downloaded the wheel, install it from the download folder instead.

```sh
python -m pip install ./emf_hand_sdk-0.1.1-py3-none-any.whl
```

The package name is `emf-hand-sdk`. Import it as `emf_hand_sdk`. The client uses only the Python standard library at runtime.

## Start the CLI in one terminal

Choose the archive for your computer. Keep the extracted files together in a writable folder. Close other programs that are using the glove's serial port, connect the glove and start the CLI.

**Windows x64** — Extract `emf-hand-cli-v0.1.1-windows-x86_64.zip`. Open PowerShell in the folder containing `emf.cmd`. The CLI includes its own Python interpreter.

```powershell
.\emf.cmd doctor
.\emf.cmd
```

**Ubuntu 24.04 x86_64** — Use CPython 3.12 and an account with read and write access to the glove's serial port. Download the archive and its matching SHA-256 file from the table above. Start in the download folder.

```sh
sha256sum -c emf-hand-cli-v0.1.1-linux-x86_64.tar.gz.sha256
tar -xzf emf-hand-cli-v0.1.1-linux-x86_64.tar.gz
cd emf-hand-cli-v0.1.1-linux-x86_64
./emf doctor
./emf
```

**macOS on Apple Silicon** — Use an arm64 terminal with a native CPython 3.12 installation available as `python3.12`. Start in the download folder.

```sh
tar -xzf emf-hand-cli-v0.1.1-macos-arm64.tar.gz
cd emf-hand-cli-v0.1.1-macos-arm64
./emf doctor
./emf
```

In **USB & Positions**, check that the glove appears on the correct side and that its positions change as you move. If acquisition is off, press Space once. Leave the CLI running.

## Read a position in a second terminal

Use the Python environment where you installed the SDK. Run this example from the folder containing `emf.cmd` or `emf`. If you wear only the right glove, change `"left"` to `"right"`.

```python
import os
from emf_hand_sdk import EMFClient

client = EMFClient("./emf.cmd" if os.name == "nt" else "./emf")
frame = client.get_sensor_frame("left", timeout=3)
print(frame.relative_position("S1", unit="mm"))
```

The result is an XYZ tuple in millimetres relative to that glove's transmitter. `None` means S1 has no position for this frame. A `TimeoutError` means no fresh frame with an available position arrived in three seconds.

## Track a fingertip

[Calibrate the hand](CALIBRATION.md), then open **Live CLI** for that hand in the first terminal. Continue in the same Python session.

```python
with client.skeletons("left") as frames:
    for frame in frames:
        if frame.valid:
            print(frame.position("index_tip", unit="mm"))
            break
```

The fingertip coordinates are in the skeleton's wrist frame. See the [Python API](SDK.md) for frame types, coordinate systems and error handling.

## More examples

- [Example reader](examples/read_stream.py) prints live receiver positions or a tracked fingertip. Run `python examples/read_stream.py --help` from this checkout after installing the SDK.
- [Stream formats](STREAMS.md) covers JSON Lines for consumers in other languages.
- [Calibration and file exchange](CALIBRATION.md) explains how to use a `.cal` file from Squirrel EMF Studio.

Run the tests from the root of the source checkout with `python -m unittest discover -s tests -v`. They use simulated streams and require no glove.
