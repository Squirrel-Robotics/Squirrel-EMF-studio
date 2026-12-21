# Calibration and file exchange

EMF Hand CLI v0.1 can stream S1–S6 positions as soon as USB acquisition is active. To read a 21-point skeleton, calibrate the hand or import a validated `.cal` file and then start **Live CLI**.

## Calibrate in the CLI

1. [Start the CLI](README.md) and open **USB & Positions**. Confirm the hand side and check that the points move with the glove.
2. Open **Sensor Mapping**. Assign S1–S6 to the physical fingers, wrist or **Disabled**. Check the wiring by moving one finger at a time.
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

[Squirrel EMF Studio v0.1](https://github.com/Squirrel-Robotics/Squirrel-EMF-studio/releases/tag/v0.1) can export a calibrated left hand, right hand or both hands in one file. Open **导出标定** and choose the required hand or pair. Use **下载 → 打开下载目录** to locate the file. Close Studio before starting the CLI so that the serial port is free.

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
