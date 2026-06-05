# Alarm Clock CLI

A lightweight command-line alarm clock built with pure Python 3.10+ and a single optional dependency (`playsound`) for audio playback.

## Requirements

- Python 3.10 or newer
- macOS, Linux, or Windows

## Install

```bash
cd alarm_clock
pip install -r requirements.txt
```

If `playsound` fails to install or play audio, the app falls back automatically to system players (`afplay` on macOS, `aplay` on Linux, `start` on Windows), then to the terminal bell.

> **Note:** Use `python3` if `python` is not on your PATH (common on macOS):
> ```bash
> python3 main.py list
> ```

## Usage

All commands are run from the `alarm_clock/` directory:

### Set an alarm

Set an alarm for 07:30 today (or tomorrow if that time has already passed). The process stays in the foreground and counts down until the alarm fires.

```bash
python3 main.py set 07:30
```

Set an alarm with a custom label:

```bash
python3 main.py set 07:30 "Wake up"
```

When the alarm fires, you'll see an ASCII banner, hear the alarm sound, and get a prompt:

```
Snooze [5m] / dismiss? (s/d):
```

Press `s` to snooze for 5 minutes, or `d` (or Enter) to dismiss.

Press **Ctrl+C** at any time during the countdown to cancel:

```
Alarm cancelled. Goodbye.
```

### List pending alarms

View all alarms saved to `~/.alarm_clock/alarms.json`:

```bash
python3 main.py list
```

Example output:

```
ID         FIRE AT                LABEL
--------------------------------------------------
a1b2c3d4   2026-06-06 07:30:00    Wake up
```

### Cancel an alarm

Cancel a pending alarm by its ID (full ID or first 8 characters):

```bash
python3 main.py cancel a1b2c3d4
```

Useful when an alarm is counting down in another terminal — the waiting process will detect the cancellation.

### Snooze an alarm

Snooze a pending alarm from another terminal (default: 5 minutes):

```bash
python3 main.py snooze a1b2c3d4
```

Snooze for a custom duration:

```bash
python3 main.py snooze a1b2c3d4 10
```

## Custom alarm sound

By default, the app generates a beep WAV file at `~/.alarm_clock/beep.wav` on first run.

To use your own sound, place an MP3 file named `beep.mp3` next to the source modules:

```
alarm_clock/
  beep.mp3    ← your custom sound
  main.py
  audio.py
  ...
```

The app tries `beep.mp3` first, then the generated WAV, then system audio players, then the terminal bell.

Supported formats depend on your playback method:

| Method | Typical formats |
|--------|-----------------|
| `playsound` | MP3, WAV |
| `afplay` (macOS) | MP3, WAV, AIFF, etc. |
| `aplay` (Linux) | WAV only |
| Windows `start` | Depends on default app |

For maximum compatibility across platforms, WAV is the safest choice — rename your file to `beep.mp3` or replace `~/.alarm_clock/beep.wav` directly.

## Data storage

Alarms are persisted to:

```
~/.alarm_clock/alarms.json
```

Each alarm has a short 8-character UUID, a label, a fire datetime, and a status (`pending`, `cancelled`, or `fired`).

## Project structure

```
alarm_clock/
  main.py          # CLI entry point
  alarm.py         # Alarm model and scheduling logic
  store.py         # JSON persistence
  audio.py         # Cross-platform audio playback
  requirements.txt # playsound only
  README.md
```
