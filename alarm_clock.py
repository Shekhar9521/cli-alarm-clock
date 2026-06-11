#!/usr/bin/env python3
"""
╔══════════════════════════════════════════╗
║          ⏰  CLI Alarm Clock  ⏰         ║
╚══════════════════════════════════════════╝

A feature-rich command-line alarm clock application.

Features:
  • Set one-time or repeating alarms
  • Label your alarms
  • Snooze triggered alarms
  • Persistent alarm list during session
  • Colorful, interactive terminal UI
"""

import os
import sys

# Force UTF-8 mode on Windows so emoji and special chars don't crash argparse/print
if sys.platform == "win32":
    os.environ.setdefault("PYTHONUTF8", "1")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import datetime
import json
import threading
import time
import uuid

# ─── ANSI Color Codes ────────────────────────────────────────────────────────

class Colors:
    RESET      = "\033[0m"
    BOLD       = "\033[1m"
    DIM        = "\033[2m"
    ITALIC     = "\033[3m"
    UNDERLINE  = "\033[4m"
    BLINK      = "\033[5m"

    BLACK      = "\033[30m"
    RED        = "\033[31m"
    GREEN      = "\033[32m"
    YELLOW     = "\033[33m"
    BLUE       = "\033[34m"
    MAGENTA    = "\033[35m"
    CYAN       = "\033[36m"
    WHITE      = "\033[37m"

    BG_RED     = "\033[41m"
    BG_GREEN   = "\033[42m"
    BG_YELLOW  = "\033[43m"
    BG_BLUE    = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN    = "\033[46m"

    BRIGHT_RED     = "\033[91m"
    BRIGHT_GREEN   = "\033[92m"
    BRIGHT_YELLOW  = "\033[93m"
    BRIGHT_BLUE    = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN    = "\033[96m"
    BRIGHT_WHITE   = "\033[97m"


# ─── Utility Helpers ─────────────────────────────────────────────────────────

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def bell():
    """Emit a terminal bell character to produce an audible beep."""
    sys.stdout.write("\a")
    sys.stdout.flush()


def colorize(text, *codes):
    return "".join(codes) + text + Colors.RESET


def print_banner():
    banner = f"""
{colorize("╔══════════════════════════════════════════════════════╗", Colors.BRIGHT_CYAN, Colors.BOLD)}
{colorize("║", Colors.BRIGHT_CYAN, Colors.BOLD)}  {colorize("⏰", Colors.BRIGHT_YELLOW)}  {colorize("A L A R M   C L O C K", Colors.BRIGHT_WHITE, Colors.BOLD)}                     {colorize("║", Colors.BRIGHT_CYAN, Colors.BOLD)}
{colorize("║", Colors.BRIGHT_CYAN, Colors.BOLD)}     {colorize("Your terminal-based alarm companion", Colors.DIM)}          {colorize("║", Colors.BRIGHT_CYAN, Colors.BOLD)}
{colorize("╚══════════════════════════════════════════════════════╝", Colors.BRIGHT_CYAN, Colors.BOLD)}
"""
    print(banner)


def print_clock():
    now = datetime.datetime.now()
    time_str = now.strftime("%H:%M:%S")
    date_str = now.strftime("%A, %B %d, %Y")
    print(f"  {colorize('🕐 Current Time:', Colors.DIM)} {colorize(time_str, Colors.BRIGHT_GREEN, Colors.BOLD)}  {colorize(date_str, Colors.DIM)}")
    print()


def format_time_remaining(target: datetime.datetime) -> str:
    now = datetime.datetime.now()
    diff = target - now
    if diff.total_seconds() <= 0:
        return colorize("NOW!", Colors.BRIGHT_RED, Colors.BOLD, Colors.BLINK)
    total_seconds = int(diff.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return colorize(" ".join(parts), Colors.BRIGHT_YELLOW)


# ─── Alarm Data Model ────────────────────────────────────────────────────────

class Alarm:
    def __init__(self, alarm_time: datetime.datetime, label: str = "",
                 repeat: bool = False, alarm_id: str = None):
        self.id = alarm_id or uuid.uuid4().hex[:8]
        self.alarm_time = alarm_time
        self.label = label or "Alarm"
        self.repeat = repeat  # If True, repeats daily
        self.triggered = False
        self.dismissed = False
        self.snoozed_until = None

    @property
    def effective_time(self) -> datetime.datetime:
        """Return snooze time if snoozed, otherwise the original alarm time."""
        if self.snoozed_until and self.snoozed_until > datetime.datetime.now():
            return self.snoozed_until
        return self.alarm_time

    @property
    def is_due(self) -> bool:
        now = datetime.datetime.now()
        return now >= self.effective_time and not self.dismissed

    def snooze(self, minutes: int = 5):
        self.snoozed_until = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
        self.triggered = False

    def dismiss(self):
        self.dismissed = True
        if self.repeat:
            # Reschedule for the next day
            self.alarm_time += datetime.timedelta(days=1)
            self.dismissed = False
            self.triggered = False
            self.snoozed_until = None

    def __repr__(self):
        status = "✅" if self.dismissed else ("💤" if self.snoozed_until else "⏰")
        time_str = self.alarm_time.strftime("%H:%M")
        repeat_str = colorize(" 🔁 daily", Colors.CYAN) if self.repeat else ""
        return (f"  {colorize(self.id, Colors.DIM)} │ {status} "
                f"{colorize(time_str, Colors.BRIGHT_WHITE, Colors.BOLD)} │ "
                f"{colorize(self.label, Colors.BRIGHT_CYAN)}{repeat_str}")


# ─── Alarm Manager ───────────────────────────────────────────────────────────

class AlarmManager:
    SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".alarms.json")

    def __init__(self):
        self.alarms: list[Alarm] = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._alert_event = threading.Event()  # Signals when an alarm fires
        self._checker_thread = None
        self.load()

    # ── Persistence ──────────────────────────────────────────────────────

    def save(self):
        data = []
        with self._lock:
            for a in self.alarms:
                data.append({
                    "id": a.id,
                    "time": a.alarm_time.isoformat(),
                    "label": a.label,
                    "repeat": a.repeat,
                    "dismissed": a.dismissed,
                })
        try:
            with open(self.SAVE_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass

    def load(self):
        if not os.path.exists(self.SAVE_FILE):
            return
        try:
            with open(self.SAVE_FILE, "r") as f:
                data = json.load(f)
            for entry in data:
                alarm_time = datetime.datetime.fromisoformat(entry["time"])
                # Skip non-repeating alarms that are in the past and dismissed
                if entry.get("dismissed", False) and not entry.get("repeat", False):
                    continue
                alarm = Alarm(
                    alarm_time=alarm_time,
                    label=entry.get("label", "Alarm"),
                    repeat=entry.get("repeat", False),
                    alarm_id=entry.get("id"),
                )
                # If a non-repeating alarm is in the past but NOT dismissed, keep it
                if alarm_time < datetime.datetime.now() and not entry.get("repeat", False):
                    alarm.triggered = True
                self.alarms.append(alarm)
        except (json.JSONDecodeError, OSError, KeyError):
            pass

    # ── CRUD ─────────────────────────────────────────────────────────────

    def add_alarm(self, alarm_time: datetime.datetime, label: str = "",
                  repeat: bool = False) -> Alarm:
        alarm = Alarm(alarm_time=alarm_time, label=label, repeat=repeat)
        with self._lock:
            self.alarms.append(alarm)
        self.save()
        return alarm

    def remove_alarm(self, alarm_id: str) -> bool:
        with self._lock:
            for i, a in enumerate(self.alarms):
                if a.id == alarm_id:
                    self.alarms.pop(i)
                    self.save()
                    return True
        return False

    def get_active_alarms(self) -> list[Alarm]:
        with self._lock:
            return [a for a in self.alarms if not a.dismissed]

    def get_triggered_alarms(self) -> list[Alarm]:
        with self._lock:
            return [a for a in self.alarms if a.is_due and not a.triggered]

    # ── Background Checker ───────────────────────────────────────────────

    def start_checker(self):
        self._stop_event.clear()
        self._checker_thread = threading.Thread(target=self._check_loop, daemon=True)
        self._checker_thread.start()

    def stop_checker(self):
        self._stop_event.set()

    def _check_loop(self):
        while not self._stop_event.is_set():
            triggered = self.get_triggered_alarms()
            for alarm in triggered:
                alarm.triggered = True
                self._alert_event.set()
            time.sleep(0.5)


# ─── Alarm Alert Display ─────────────────────────────────────────────────────

def show_alarm_alert(alarm: Alarm) -> str:
    """Display a dramatic alarm alert and return user action."""
    border = colorize("!" * 56, Colors.BRIGHT_RED, Colors.BOLD)
    print()
    print(border)
    print(colorize("  🔔🔔🔔  ALARM!  ALARM!  ALARM!  🔔🔔🔔", Colors.BRIGHT_RED, Colors.BOLD, Colors.BLINK))
    print(border)
    print()
    print(f"    {colorize('⏰', Colors.BRIGHT_YELLOW)}  {colorize(alarm.label, Colors.BRIGHT_WHITE, Colors.BOLD)}")
    print(f"    {colorize('Time:', Colors.DIM)} {colorize(alarm.alarm_time.strftime('%H:%M'), Colors.BRIGHT_GREEN, Colors.BOLD)}")
    if alarm.repeat:
        print(f"    {colorize('🔁 Repeating daily', Colors.CYAN)}")
    print()
    print(border)

    # Sound the bell multiple times
    for _ in range(5):
        bell()
        time.sleep(0.3)

    print()
    print(f"  {colorize('[d]', Colors.BRIGHT_GREEN, Colors.BOLD)} Dismiss    "
          f"{colorize('[s]', Colors.BRIGHT_YELLOW, Colors.BOLD)} Snooze 5 min    "
          f"{colorize('[s10]', Colors.BRIGHT_YELLOW, Colors.BOLD)} Snooze 10 min")
    print()

    while True:
        choice = input(colorize("  ▸ Action: ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip().lower()
        if choice == "d":
            return "dismiss"
        elif choice == "s":
            return "snooze_5"
        elif choice.startswith("s") and choice[1:].isdigit():
            return f"snooze_{choice[1:]}"
        else:
            print(colorize("    Invalid choice. Use [d], [s], or [s<minutes>].", Colors.RED))


# ─── Interactive Menu ─────────────────────────────────────────────────────────

def parse_alarm_time(time_str: str) -> datetime.datetime:
    """Parse a time string like '14:30', '2:30pm', '14:30:00' into a datetime for today or tomorrow."""
    time_str = time_str.strip().lower()
    now = datetime.datetime.now()

    formats = [
        ("%H:%M", False),
        ("%H:%M:%S", False),
        ("%I:%M%p", False),
        ("%I:%M %p", False),
        ("%I%p", False),
        ("%I %p", False),
    ]

    parsed_time = None
    for fmt, _ in formats:
        try:
            parsed = datetime.datetime.strptime(time_str, fmt)
            parsed_time = parsed.time()
            break
        except ValueError:
            continue

    # Also try "+Xm" or "+Xh" relative formats
    if parsed_time is None:
        if time_str.startswith("+"):
            relative = time_str[1:]
            if relative.endswith("m") and relative[:-1].isdigit():
                minutes = int(relative[:-1])
                target = now + datetime.timedelta(minutes=minutes)
                return target
            elif relative.endswith("h") and relative[:-1].isdigit():
                hours = int(relative[:-1])
                target = now + datetime.timedelta(hours=hours)
                return target
            elif relative.endswith("s") and relative[:-1].isdigit():
                seconds = int(relative[:-1])
                target = now + datetime.timedelta(seconds=seconds)
                return target

    if parsed_time is None:
        raise ValueError(f"Cannot parse time: '{time_str}'")

    target = now.replace(
        hour=parsed_time.hour,
        minute=parsed_time.minute,
        second=parsed_time.second,
        microsecond=0,
    )

    # If the time is in the past, schedule for tomorrow
    if target <= now:
        target += datetime.timedelta(days=1)

    return target


def print_menu():
    print(colorize("  ┌──────────────────────────────────────┐", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + colorize("  Commands:                            ", Colors.BOLD) + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('add', Colors.BRIGHT_GREEN, Colors.BOLD)}     ─  Set a new alarm             " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('list', Colors.BRIGHT_GREEN, Colors.BOLD)}    ─  View all alarms             " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('delete', Colors.BRIGHT_GREEN, Colors.BOLD)}  ─  Remove an alarm              " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('clear', Colors.BRIGHT_GREEN, Colors.BOLD)}   ─  Remove all alarms            " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('help', Colors.BRIGHT_GREEN, Colors.BOLD)}    ─  Show this menu               " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  │", Colors.BRIGHT_BLUE) + f"    {colorize('quit', Colors.BRIGHT_GREEN, Colors.BOLD)}    ─  Exit the application         " + colorize("│", Colors.BRIGHT_BLUE))
    print(colorize("  └──────────────────────────────────────┘", Colors.BRIGHT_BLUE))
    print()


def cmd_add(manager: AlarmManager):
    print()
    print(colorize("  ── Set New Alarm ─────────────────────────", Colors.BRIGHT_MAGENTA, Colors.BOLD))
    print()
    print(f"  {colorize('Time formats:', Colors.DIM)} 14:30 │ 2:30pm │ +10m │ +1h │ +30s")
    print()

    while True:
        time_str = input(colorize("  ▸ Time: ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip()
        if not time_str:
            print(colorize("    Cancelled.", Colors.DIM))
            return
        try:
            alarm_time = parse_alarm_time(time_str)
            break
        except ValueError as e:
            print(colorize(f"    ✗ {e}", Colors.RED))
            print()

    label = input(colorize("  ▸ Label (optional): ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip()
    if not label:
        label = "Alarm"

    repeat_str = input(colorize("  ▸ Repeat daily? [y/N]: ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip().lower()
    repeat = repeat_str in ("y", "yes")

    alarm = manager.add_alarm(alarm_time, label, repeat)
    print()
    print(f"  {colorize('✓', Colors.BRIGHT_GREEN, Colors.BOLD)} Alarm set! "
          f"{colorize(alarm.alarm_time.strftime('%H:%M:%S'), Colors.BRIGHT_WHITE, Colors.BOLD)} "
          f"({format_time_remaining(alarm.alarm_time)} from now)")
    if repeat:
        print(f"    {colorize('🔁 Will repeat daily', Colors.CYAN)}")
    print()


def cmd_list(manager: AlarmManager):
    alarms = manager.get_active_alarms()
    print()
    print(colorize("  ── Active Alarms ─────────────────────────", Colors.BRIGHT_MAGENTA, Colors.BOLD))
    print()

    if not alarms:
        print(colorize("    No alarms set. Use 'add' to create one!", Colors.DIM))
    else:
        print(f"  {colorize('ID', Colors.DIM)}       │ {colorize('Status', Colors.DIM)}  {colorize('Time', Colors.DIM)}  │ "
              f"{colorize('Label', Colors.DIM)}              {colorize('Remaining', Colors.DIM)}")
        print(colorize("  ─────────┼─────────────┼──────────────────────────", Colors.DIM))
        for alarm in sorted(alarms, key=lambda a: a.effective_time):
            remaining = format_time_remaining(alarm.effective_time)
            snoozed = colorize(" [snoozed]", Colors.YELLOW) if alarm.snoozed_until else ""
            print(f"{alarm}  {remaining}{snoozed}")
    print()


def cmd_delete(manager: AlarmManager):
    alarms = manager.get_active_alarms()
    if not alarms:
        print(colorize("\n    No alarms to delete.\n", Colors.DIM))
        return

    cmd_list(manager)
    alarm_id = input(colorize("  ▸ Alarm ID to delete (or 'cancel'): ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip()
    if alarm_id.lower() == "cancel":
        print(colorize("    Cancelled.", Colors.DIM))
        return

    if manager.remove_alarm(alarm_id):
        print(colorize(f"\n  ✓ Alarm {alarm_id} deleted.\n", Colors.BRIGHT_GREEN, Colors.BOLD))
    else:
        print(colorize(f"\n  ✗ No alarm found with ID '{alarm_id}'.\n", Colors.RED))


def cmd_clear(manager: AlarmManager):
    count = len(manager.alarms)
    if count == 0:
        print(colorize("\n    No alarms to clear.\n", Colors.DIM))
        return

    confirm = input(colorize(f"  ▸ Clear all {count} alarm(s)? [y/N]: ", Colors.BRIGHT_RED, Colors.BOLD)).strip().lower()
    if confirm in ("y", "yes"):
        with manager._lock:
            manager.alarms.clear()
        manager.save()
        print(colorize(f"\n  ✓ All alarms cleared.\n", Colors.BRIGHT_GREEN, Colors.BOLD))
    else:
        print(colorize("    Cancelled.", Colors.DIM))


# ─── Main Loop ───────────────────────────────────────────────────────────────

def main():
    # Enable ANSI colors on Windows
    if os.name == "nt":
        os.system("")  # Enables ANSI escape sequences in Windows terminal

    parser = argparse.ArgumentParser(
        description="⏰ CLI Alarm Clock — Set, manage, and snooze alarms from your terminal.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python alarm_clock.py                  Launch interactive mode
  python alarm_clock.py add 14:30        Quick-add an alarm for 2:30 PM
  python alarm_clock.py add +10m         Quick-add an alarm 10 minutes from now
  python alarm_clock.py add 7:00am -l "Wake up" -r   Repeating daily alarm
  python alarm_clock.py list             List all active alarms
  python alarm_clock.py delete <id>      Delete a specific alarm
  python alarm_clock.py clear            Remove all alarms
        """,
    )
    subparsers = parser.add_subparsers(dest="command")

    # add
    add_parser = subparsers.add_parser("add", help="Add a new alarm")
    add_parser.add_argument("time", help="Time for the alarm (e.g. 14:30, 2:30pm, +10m, +1h)")
    add_parser.add_argument("-l", "--label", default="Alarm", help="Label for the alarm")
    add_parser.add_argument("-r", "--repeat", action="store_true", help="Repeat the alarm daily")

    # list
    subparsers.add_parser("list", help="List all active alarms")

    # delete
    del_parser = subparsers.add_parser("delete", help="Delete an alarm by ID")
    del_parser.add_argument("alarm_id", help="The alarm ID to delete")

    # clear
    subparsers.add_parser("clear", help="Clear all alarms")

    args = parser.parse_args()
    manager = AlarmManager()

    # ── Non-interactive (one-shot) commands ──
    if args.command == "add":
        try:
            alarm_time = parse_alarm_time(args.time)
        except ValueError as e:
            print(colorize(f"Error: {e}", Colors.RED))
            sys.exit(1)
        alarm = manager.add_alarm(alarm_time, args.label, args.repeat)
        print(f"  {colorize('✓', Colors.BRIGHT_GREEN, Colors.BOLD)} Alarm set: "
              f"{colorize(alarm.alarm_time.strftime('%H:%M:%S'), Colors.BRIGHT_WHITE, Colors.BOLD)} "
              f"— {colorize(alarm.label, Colors.BRIGHT_CYAN)} "
              f"({format_time_remaining(alarm.alarm_time)} from now)")
        print(colorize("\n  ⚠ Run without arguments to enter interactive mode and receive alerts.\n", Colors.YELLOW))
        return

    if args.command == "list":
        cmd_list(manager)
        return

    if args.command == "delete":
        if manager.remove_alarm(args.alarm_id):
            print(colorize(f"  ✓ Alarm {args.alarm_id} deleted.", Colors.BRIGHT_GREEN, Colors.BOLD))
        else:
            print(colorize(f"  ✗ No alarm found with ID '{args.alarm_id}'.", Colors.RED))
        return

    if args.command == "clear":
        with manager._lock:
            manager.alarms.clear()
        manager.save()
        print(colorize("  ✓ All alarms cleared.", Colors.BRIGHT_GREEN, Colors.BOLD))
        return

    # ── Interactive mode ─────────────────────────────────────────────────
    clear_screen()
    print_banner()
    print_clock()
    print_menu()

    manager.start_checker()

    try:
        while True:
            # Check for triggered alarms before each prompt
            if manager._alert_event.is_set():
                manager._alert_event.clear()
                with manager._lock:
                    triggered = [a for a in manager.alarms if a.triggered and not a.dismissed and a.is_due]
                for alarm in triggered:
                    action = show_alarm_alert(alarm)
                    if action == "dismiss":
                        alarm.dismiss()
                        repeat_msg = " (rescheduled for tomorrow)" if alarm.repeat and not alarm.dismissed else ""
                        print(colorize(f"  ✓ Alarm dismissed.{repeat_msg}\n", Colors.BRIGHT_GREEN, Colors.BOLD))
                    elif action.startswith("snooze_"):
                        minutes = int(action.split("_")[1])
                        alarm.snooze(minutes)
                        print(colorize(f"  💤 Snoozed for {minutes} minutes.\n", Colors.BRIGHT_YELLOW, Colors.BOLD))
                    manager.save()

            try:
                cmd = input(colorize("  ⏰ ▸ ", Colors.BRIGHT_CYAN, Colors.BOLD)).strip().lower()
            except EOFError:
                break

            if not cmd:
                continue
            elif cmd in ("add", "a", "new"):
                cmd_add(manager)
            elif cmd in ("list", "ls", "l"):
                cmd_list(manager)
            elif cmd in ("delete", "del", "rm", "remove"):
                cmd_delete(manager)
            elif cmd in ("clear",):
                cmd_clear(manager)
            elif cmd in ("help", "h", "?"):
                print_menu()
            elif cmd in ("time", "clock", "now"):
                print_clock()
            elif cmd in ("quit", "q", "exit"):
                print(colorize("\n  👋 Goodbye! Sweet dreams. ⏰\n", Colors.BRIGHT_MAGENTA, Colors.BOLD))
                break
            else:
                print(colorize(f"    Unknown command: '{cmd}'. Type 'help' for options.\n", Colors.RED))

    except KeyboardInterrupt:
        print(colorize("\n\n  👋 Interrupted. Goodbye!\n", Colors.BRIGHT_MAGENTA, Colors.BOLD))
    finally:
        manager.stop_checker()
        manager.save()


if __name__ == "__main__":
    main()
