# ⏰ CLI Alarm Clock

A feature-rich, colorful command-line alarm clock built with Python. Set, manage, snooze, and dismiss alarms — all from your terminal.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)
![Dependencies](https://img.shields.io/badge/Dependencies-None-brightgreen)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎯 **Interactive Mode** | Full menu-driven TUI with colored output and live alarm monitoring |
| ⚡ **One-Shot CLI** | Quick `add`, `list`, `delete`, `clear` subcommands for scripting |
| 🕐 **Flexible Time Formats** | `14:30`, `2:30pm`, `+10m`, `+1h`, `+30s` — absolute & relative |
| 💤 **Snooze** | Snooze for 5 minutes (default) or any custom duration |
| 🔁 **Repeat Daily** | Alarms auto-reschedule for the next day after dismissal |
| 💾 **Persistent Storage** | Alarms saved to `.alarms.json` — survives app restarts |
| 🔔 **Audible Alert** | Terminal bell beeps when alarm fires |
| 📦 **Zero Dependencies** | Pure Python standard library — nothing to install |

---

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher

### Setup

```bash
# Clone the repository
git clone https://github.com/Shekhar9521/cli-alarm-clock.git
cd cli-alarm-clock

# No dependencies to install — just run it!
python alarm_clock.py
```

---

## 📖 Usage

### Interactive Mode (Recommended)

Launch the full interactive TUI where alarms are monitored in real-time:

```bash
python alarm_clock.py
```

You'll see a colorful interface with these commands:

| Command | Shortcut | Description |
|---|---|---|
| `add` | `a`, `new` | Set a new alarm |
| `list` | `l`, `ls` | View all active alarms |
| `delete` | `del`, `rm` | Remove an alarm by ID |
| `clear` | — | Remove all alarms |
| `time` | `now`, `clock` | Show current time |
| `help` | `h`, `?` | Show command menu |
| `quit` | `q`, `exit` | Exit the application |

### One-Shot CLI Commands

Perfect for quick operations or scripting:

```bash
# Set an alarm for 2:30 PM
python alarm_clock.py add 14:30

# Set an alarm 10 minutes from now with a label
python alarm_clock.py add +10m -l "Take a break"

# Set a repeating daily alarm
python alarm_clock.py add 7:00am -l "Wake up!" -r

# Set an alarm 30 seconds from now
python alarm_clock.py add +30s -l "Quick reminder"

# List all active alarms
python alarm_clock.py list

# Delete a specific alarm by ID
python alarm_clock.py delete abc12345

# Clear all alarms
python alarm_clock.py clear
```

> ⚠️ **Note:** Alarms only fire in **interactive mode**. One-shot commands just manage the alarm list.

### Time Format Reference

| Format | Example | Description |
|---|---|---|
| `HH:MM` | `14:30` | 24-hour time (today, or tomorrow if past) |
| `HH:MM:SS` | `14:30:00` | 24-hour time with seconds |
| `H:MMam/pm` | `2:30pm` | 12-hour time |
| `+Xs` | `+30s` | Seconds from now |
| `+Xm` | `+10m` | Minutes from now |
| `+Xh` | `+2h` | Hours from now |

---

## 🔔 When an Alarm Fires

In interactive mode, when an alarm goes off you'll see:

```
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
  🔔🔔🔔  ALARM!  ALARM!  ALARM!  🔔🔔🔔
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

    ⏰  Wake up!
    Time: 07:00

!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

  [d] Dismiss    [s] Snooze 5 min    [s10] Snooze 10 min
```

**Actions:**
- Press `d` — Dismiss the alarm (repeating alarms reschedule for tomorrow)
- Press `s` — Snooze for 5 minutes
- Press `s<N>` — Snooze for N minutes (e.g., `s10` for 10 minutes)

---

## 💾 Data Storage

Alarms are saved to `.alarms.json` in the same directory as the script. This file is automatically created and updated — no configuration needed.

---

## 🛠️ Project Structure

```
cli-alarm-clock/
├── alarm_clock.py    # Main application (single file)
├── .alarms.json      # Auto-generated alarm storage
└── README.md         # This file
```

---

## 🤝 Contributing

Contributions are welcome! Feel free to:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License. See below:

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## ⭐ Show Your Support

If you found this project helpful, give it a ⭐ on GitHub!
