# Calibration and file exchange

EMF Hand CLI v0.1.1 can stream S1–S6 positions as soon as USB acquisition is active. To read a 21-point skeleton, calibrate the hand or import a validated `.cal` file and then start **Live CLI**.

## Save a mapping in Windows Studio

In **串口调试**, choose the correct hand and assign S1–S6. Select **保存映射** and wait for **已保存并核对**. Check the six roles in the table and in the calibration view. If saving fails, the selectors can still contain your edits. Wait for any active recording or calibration to finish, retry the save, and confirm the roles before collecting new calibration data.

Studio and each extracted CLI folder keep separate USB mappings. Importing a calibration does not overwrite the CLI channel assignments. After changing finger assignments, recalibrate the hand and restart the live session. If Live CLI was already running, exit the CLI completely and reopen it from the same directory.

## Calibrate in the CLI

1. [Start the CLI](README.md) and open **USB & Positions**. Confirm the hand side and check that the points move with the glove.
2. Open **Sensor Mapping**. Assign S1–S6 to the physical fingers, wrist or **Disabled**. Choose **Save assignments** and press Enter. Check the wiring by moving one finger at a time.
3. Choose **Calibration (CPU)** and select the hand. Either hand can go first.
4. Follow the countdowns. Open the hand naturally, touch the little-finger base with the thumb, then pinch each of the other four fingertips in turn. During flexion, move the four fingers first and move the thumb on its own cue. Follow the final open-hand prompt if shown.
5. If a wrist receiver is assigned, follow **Step 8** when prompted. Rest the forearm on a table with the hand over the edge and the palm down. Start with the wrist straight and fingers open. Bend the wrist down about 30 degrees while keeping the forearm steady and the same finger shape.
6. Check the calibration result. After it passes, open **Live CLI** for that hand. Check that the skeleton follows each finger before subscribing from Python.

Press Esc to leave a menu or cancel a calibration. Press Ctrl+C in the live skeleton view to return to the menu. If you change the wearer, fit, receiver placement or mapping, recalibrate the affected hand.

## Ubuntu pose guide and wrist tracking

Use a terminal at least 80 columns wide and 24 rows high to see the pose guide next to the countdown. In **Calibration (CPU)**, select your hand and choose **Start finger calibration**.

- During **PREPARE**, match the reference pose. For each fingertip pinch, hold light contact throughout the one-second **CAPTURE - RECORDING** phase.
- In **Step 7**, curl and extend the four fingers first. Wait for **THUMB** before moving the thumb on its own. Follow the final open-hand cue, then relax your fingers during **FITTING & VALIDATION**. The timer shows elapsed time.
- If you assigned a **Wrist** receiver, **Step 8** follows successful finger validation. Hold the straight-wrist reference first, then bend the palm down about 30° without changing the finger pose. Each phase gives you three seconds to prepare and two seconds to hold still. To repeat only this step, select **Step 8 · Wrist calibration** from the calibration menu.

Reopen **Live CLI** for the calibrated hand. A pale **Wrist** line shows the forearm reference when the wrist transform is available. The viewer reloads a changed wrist calibration on entry. The SDK continues to return 21 landmarks. The line's endpoint is a visual reference only.

## Use Squirrel EMF Studio on Windows

[Squirrel EMF Studio v0.1.5](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/tag/v0.1.5) can export a calibrated left hand, right hand or both hands in one file. Open **导出标定** and choose the required hand or pair. Use **下载 → 打开下载目录** to locate the file. Close Studio before starting the CLI so that the serial port is free.

### Pair a glove with Dongle52

Use the NoTouch 2M glove with H7 firmware V0.1.2Y and a Dongle52 V0.1.3A receiver. Insert the receiver and connect the glove by USB. Finish any recording or calibration and stop Live Hands, serial capture and Body polling before pairing.

1. Open **设备绑定** and click **刷新设备**. Select the receiver and choose **读取当前绑定**.
2. Select the glove USB port for the correct hand. If the port has a generic USB name, check the physical L/R label. Select **读取 ID**. Preserve spaces, case and leading zeroes.
3. Review the current and new IDs before confirming a change. Studio writes only that hand's receiver slot and reads back both slots. The glove ID stays unchanged. If a write is interrupted, read the current binding again before retrying.
4. Complete finger and wrist calibration over USB. Start wired tracking in Live Hands for all hands you plan to use. Check that the skeleton follows your movements.
5. Select **有线 USB** next to **Start**, choose the wireless receiver port and confirm the displayed IDs. Both hands switch together when both are tracking. Wait for ongoing wireless motion before disconnecting the glove cables. Leave the receiver plugged in.
6. To return to wired tracking, reconnect all active gloves by USB, then select **有线 USB**. End recording before switching.

### Save and reload calibrations

Open **下载 → 打开下载目录 → AutoSave**. Each validated hand gets its own timestamped `.cal` file. Completing wrist calibration adds a new version with the matching wrist reference. Earlier files remain available.

In **双手标定 → 读取标定文件**, choose a recent autosave or **选择文件…** to load a local file. A single-hand file changes only that hand's selection. Connect the original USB glove and check its channel mapping before starting Live Hands. **切回本机标定** returns to the local profile. To create a single file containing both hands, use **导出标定**.

In Live Hands, **Input filter** controls the input smoothing for each calibrated hand. **Raw** disables input smoothing. **Responsive** and **Smooth** offer two levels of filtering. Changing this choice leaves the calibration file intact.

### Read pinch confidence in Studio v0.1.5

After the seven finger steps, review each thumb-to-finger pinch in the calibration report. The gap is the estimated distance between the fingertips. Each grade applies to that pinch.

| Estimated gap | Confidence | What to check |
|---|---|---|
| Up to and including 12 mm | High | Verify that the fingertips meet in Live Hands. |
| Over 12 mm and up to 16 mm | Medium | Repeat that pinch in Live Hands and check the gap. |
| Over 16 mm | Low | Check glove fit and sensor placement. Repeat the calibration if the virtual fingers fail to meet. |

A low grade alone does not reject calibration. Missing or invalid measurements can still fail validation. Sensor residuals, solver convergence, motion coverage and stability checks still apply. Five-finger fitting no longer stops automatically at 60 seconds. Wait for the result or choose **停止标定** to stop the task.

### Check sensor position correction

With the standard glove mounting, Studio checks the position sign of each enabled channel from the first serial frame. The check follows the saved mapping. You can inspect sensor positions before calibrating the fingers or wrist. [Wrist tracking](#add-wrist-tracking-after-the-seven-finger-steps) still requires its own calibration.

1. In **串口调试**, connect the glove on the correct side and select **传感器点**.
2. Leave **显示分界面** checked. Select **侧看分界** to see the boundary edge-on, or **重置视角** to restore the original view.
3. Read **距平面** in millimetres. Finger sensors should be on the positive side, the wrist on the negative side. A value near zero means the sensor is close to the plane. Hiding the overlay leaves correction enabled.

The device uses y = z as its boundary. The Z-up display maps the coordinates to (x, −z, y), so the same plane appears as **Y = −Z**. Within 5 mm of the boundary, Studio uses up to 100 ms of recent movement to avoid rapid sign changes. The correction preserves the original orientation quaternions and raw recordings. Check the mounting and channel assignments if a finger still moves incorrectly.

### Check the Live Hands rate

The two numbers under **Input / Solve Hz** show the sensor input rate and completed skeleton solves per second, including solves with a quality warning. The separate **FPS** counter shows window refresh. At 120 Hz, incoming frames are about 8.33 ms apart. Short bursts are normally solved frame by frame. When sustained processing falls behind, Studio combines pending updates to keep the displayed pose current. A 120 Hz input does not guarantee 120 skeleton updates per second.

### Change the Live Hands view

The default **Skeleton (21 points)**, **Bone overlay (Atlas)** and **Sensor points** all use the current pose stream. Changing views or selecting the same view again keeps recording and tracking active.

### Inspect the magnetic signal

1. Stop Live Hands tracking for the glove you want to inspect. Finish any active recording and calibration.
2. Open **串口调试** and connect that hand. Expand **磁场监测** and choose **开始监测**. This pauses pose output on that glove while you inspect the six channels. Expanding the section alone leaves tracking unchanged.
3. Choose **停止监测** or leave the tab. Studio checks for a fresh pose frame and makes up to three attempts to restore the stream. If no frames arrive, stop and reconnect that glove in **串口调试**. Check that the frame count is advancing before resuming tracking.

### Add wrist tracking after the seven finger steps

If the five-finger calibration has passed and the glove still fits the same way, you can complete the wrist step later.

1. In **串口调试**, change only the unused channel connected to the wrist receiver from **禁用** to **手腕**. Keep all five finger assignments unchanged. Choose **保存映射** and wait for **已保存并核对**. Skip this step if the wrist channel is already assigned.
2. In **双手标定**, reconnect the same glove and select the same hand and local profile. Keep the input smoothing setting unchanged. Find **继续第 8 步 · 手腕** in the progress area. **开始 8 步动作标定** restarts the entire sequence.
3. Rest the forearm on the table. Hold the wrist straight with fingers open for the reference. Follow the countdown, then bend the hand down about 30° while keeping the forearm and fingers steady. If the wrist is already calibrated, the button reads **重做第 8 步 · 手腕**.

## Import or export a calibration

Run these commands from the extracted CLI folder. For the import example, copy `emf-both.cal` to that folder first. For export, choose an output filename that does not already exist.

**Windows PowerShell**

```powershell
.\emf.cmd import .\emf-both.cal
.\emf.cmd export --side right --output .\emf-right.cal
```

**Linux and macOS**

```sh
./emf import ./emf-both.cal
./emf export --side right --output ./emf-right.cal
```

- Only `.cal` files are accepted. The file retains the device binding and validation status.
- Importing one hand preserves the other imported hand. A valid local calibration takes priority for each hand.
- Reopen **Live CLI** after importing. Only validated calibrations can drive the CLI skeleton.
- Export accepts `--side left`, `--side right` or `--side both`. The default is `both` and requires both hands to be available.

To load an exported file into Studio, open **Live Hands** and select **Import calibration...**.
