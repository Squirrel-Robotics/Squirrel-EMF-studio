# EMF Hand CLI stream formats

Keep the interactive CLI open with USB acquisition enabled. In a second terminal, open the extracted CLI folder. Choose a command below. Each writes one UTF-8 JSON object per line to standard output. Press Ctrl+C to stop the reader.

For the skeleton command, first open **Live CLI** for a [calibrated hand](CALIBRATION.md). Replace `left` with `right` or `both` as needed.

**Windows PowerShell**

```powershell
.\emf.cmd stream --type sensors --hand both
.\emf.cmd stream --type skeleton --hand left
```

**Linux and macOS**

```sh
./emf stream --type sensors --hand both
./emf stream --type skeleton --hand left
```

## Receiver positions

`emf.sensors.v1` emits one record for every selected sensor frame of each connected hand. The v0.1.1 CLI delivers these records independently of display refresh. Read continuously and check sequence numbers per hand. A change to stale state also produces a record. If a reader falls too far behind, the CLI closes the stream and reports overflow. The Python client has a separate [bounded queue](SDK.md#queue-behavior).

| Field | Meaning |
| --- | --- |
| `side` | `left` or `right` |
| `mapping` | Six channel assignments in physical order S1 through S6 |
| `xyz` | Six positions in the same order. Each available position is an XYZ vector in metres relative to that hand's transmitter. |
| `host_ns` | Monotonic host timestamp in nanoseconds, encoded as a decimal string |
| `sequence` | USB frame sequence number |

A channel assigned to `disabled` can still report a measured position. A hand without a fresh frame has null timestamps and sequence, and six null position entries. Keep missing positions as nulls. An XYZ vector of all zeros represents the transmitter origin.

## Skeletons

`emf.live_hands.v1` groups the selected sides under `hands`. Inspect the entry for each side independently. The entry can be null. Check `valid` and `status` before using `points_m`.

A valid solution contains 21 positions in metres. Index 0 is the wrist. Each finger has four nodes ordered from base to tip, starting with the thumb and ending with the little finger. The index fingertip is node 8. `position_rms_mm` reports the position residual in millimetres.

Coordinates use the solver's wrist frame by default. If `view_rotation` and `view_translation` are present, the points already reflect the wrist reference. The [Python SDK](SDK.md) exposes the translation in metres as `view_translation_m`.
