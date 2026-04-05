import asyncio
import os
import sys
import signal
from datetime import datetime, timedelta, timezone
from telethon import TelegramClient, events
from telethon.tl.types import UserStatusOnline, UserStatusOffline
from dotenv import load_dotenv

# Rich Imports
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich.columns import Columns
from rich.box import ROUNDED, DOUBLE
from rich.align import Align

# ==========================================
# CONFIGURATION & INITIALIZATION
# ==========================================
load_dotenv()

API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
TIMEZONE_OFFSET = int(os.getenv('TIMEZONE_OFFSET', 7))

TARGETS_FILE = 'targets.txt'
LOG_FILE = 'telegram_status_log.txt'

console = Console()
SESSION_STARTS = {}
SELECTED_TARGETS = []
TARGET_STATUSES = {} # target_user -> {"status": "OFFLINE", "last_seen": "Unknown", "duration": "0s"}

def get_local_time(dt=None):
    if dt is None:
        dt = datetime.now(timezone.utc)
    return dt + timedelta(hours=TIMEZONE_OFFSET)

def load_targets():
    try:
        with open(TARGETS_FILE, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []

def save_target(target):
    targets = load_targets()
    if target not in targets:
        with open(TARGETS_FILE, 'a') as f:
            f.write(f"{target}\n")
        return True
    return False

def remove_target(target):
    targets = load_targets()
    if target in targets:
        targets.remove(target)
        with open(TARGETS_FILE, 'w') as f:
            for t in targets:
                f.write(f"{t}\n")
        return True
    return False

# ==========================================
# TUI COMPONENTS
# ==========================================

class Dashboard:
    def __init__(self):
        self.logs = []
        self.max_logs = 10

    def add_log(self, message, style="info"):
        local_time = get_local_time().strftime('%I:%M:%S %p')
        icon = "●"
        if "ONLINE" in message:
            style = "bold green"
            icon = "🟢"
        elif "OFFLINE" in message:
            style = "bold red"
            icon = "🔴"
        elif "SESSION" in message:
            style = "bold cyan"
            icon = "📊"
            
        self.logs.append(Text.assemble((f"[{local_time}] ", "white"), (f"{icon} {message}", style)))
        if len(self.logs) > self.max_logs:
            self.logs.pop(0)
            
        # File Logging
        with open(LOG_FILE, 'a') as f:
            f.write(f"[{get_local_time().strftime('%Y-%m-%d %I:%M:%S %p')}] {message}\n")

    def generate_table(self):
        table = Table(box=ROUNDED, expand=True, border_style="bright_black")
        table.add_column("Target", style="cyan", no_wrap=True)
        table.add_column("Status", justify="center")
        table.add_column("Online", justify="center", style="green")
        table.add_column("Offline", justify="center", style="red")
        table.add_column("Duration", justify="right", style="yellow")

        for target, data in TARGET_STATUSES.items():
            status_text = Text(data['status'])
            if data['status'] == "ONLINE":
                status_text.stylize("bold green")
                # Calculate live duration if online
                if target in SESSION_STARTS:
                    diff = datetime.now(timezone.utc) - SESSION_STARTS[target]
                    data['duration'] = format_duration(diff)
            else:
                status_text.stylize("bold red")
            
            table.add_row(
                target, 
                status_text, 
                data.get('online_at', '---'), 
                data.get('offline_at', '---'), 
                data['duration']
            )
        return table

    def generate_layout(self):
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main", ratio=1),
            Layout(name="footer", size=3)
        )
        layout["main"].split_column(
            Layout(name="table", ratio=2),
            Layout(name="logs", ratio=1)
        )
        
        header_text = Text("TELEGRAM GHOST MONITOR v2.1", style="bold green")
        layout["header"].update(Panel(Align.center(header_text), border_style="green", box=ROUNDED))
        
        layout["table"].update(Panel(self.generate_table(), title="[bold white]Live Status Board[/]", border_style="bright_black"))
        
        log_content = Text("\n").join(self.logs)
        layout["logs"].update(Panel(log_content, title="[bold white]Operational Logs[/]", border_style="bright_black"))
        
        footer_text = Text("Press Ctrl+C to Stop Monitoring and Return to Menu", style="dim italic")
        layout["footer"].update(Panel(Align.center(footer_text), border_style="bright_black"))
        
        return layout

dashboard = Dashboard()

def format_duration(duration):
    mins, secs = divmod(duration.total_seconds(), 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{int(hours)}h {int(mins)}m"
    return f"{int(mins)}m {int(secs)}s"

def print_session_report(target_user, start_dt, end_dt):
    local_start = get_local_time(start_dt).strftime('%I:%M %p')
    local_end = get_local_time(end_dt).strftime('%I:%M %p')
    duration_str = format_duration(end_dt - start_dt)
    
    msg = f"SESSION | {target_user} was active for {duration_str} ({local_start} - {local_end})"
    dashboard.add_log(msg, "session")

# ==========================================
# TELETHON LOGIC
# ==========================================
client = None

async def init_client():
    global client
    if client is None:
        if not API_ID or not API_HASH:
            console.print("\n[bold red][!] Error:[/bold red] API_ID or API_HASH not found in .env file.")
            return None
        # Use a localized session management
        client = TelegramClient('monitor_session', int(API_ID), API_HASH)
    return client

async def user_update_handler(event):
    for target_user in SELECTED_TARGETS:
        try:
            target = await client.get_entity(target_user)
            if event.user_id == target.id:
                if event.online:
                    if target_user not in SESSION_STARTS:
                        SESSION_STARTS[target_user] = datetime.now(timezone.utc)
                    TARGET_STATUSES[target_user]["status"] = "ONLINE"
                    TARGET_STATUSES[target_user]["online_at"] = get_local_time().strftime('%I:%M:%S %p')
                    dashboard.add_log(f"{target_user} logged in (ONLINE)")
                elif getattr(event.status, 'was_online', None) or isinstance(event.status, UserStatusOffline):
                    last_seen_dt = getattr(event.status, 'was_online', None)
                    last_seen_str = "---"
                    if isinstance(last_seen_dt, datetime):
                        last_seen_str = get_local_time(last_seen_dt).strftime('%I:%M:%S %p')
                    
                    TARGET_STATUSES[target_user]["status"] = "OFFLINE"
                    TARGET_STATUSES[target_user]["offline_at"] = last_seen_str
                    dashboard.add_log(f"{target_user} disconnected (OFFLINE)")
                    
                    if target_user in SESSION_STARTS:
                        start_dt = SESSION_STARTS.pop(target_user)
                        print_session_report(target_user, start_dt, datetime.now(timezone.utc))
        except Exception:
            pass

# ==========================================
# FLOWS
# ==========================================

async def run_monitor():
    global SELECTED_TARGETS, TARGET_STATUSES
    targets = load_targets()
    if not targets:
        console.print("\n[bold yellow][!] No targets found.[/bold yellow] Add some targets first.")
        return

    menu_table = Table(show_header=False, box=ROUNDED, border_style="cyan")
    menu_table.add_column("Index", style="bold green")
    menu_table.add_column("Target", style="white")
    
    for i, t in enumerate(targets, 1):
        menu_table.add_row(f"[{i}]", t)
    menu_table.add_row(f"[{len(targets) + 1}]", "Monitor ALL targets")
    menu_table.add_row("[0]", "Cancel")

    console.print(Panel(menu_table, title="[bold cyan]Select Targets[/]", expand=False))
    
    try:
        choice = console.input("\n[bold white]Choice (0-N):[/] ").strip()
        if choice == '0': return
        idx = int(choice)
        if idx == len(targets) + 1:
            SELECTED_TARGETS = targets
        elif 1 <= idx <= len(targets):
            SELECTED_TARGETS = [targets[idx-1]]
        else:
            return
    except ValueError:
        return

    c = await init_client()
    if not c: return
    
    # Ensure client is properly connected
    if not c.is_connected():
        with console.status("[bold green]Connecting to Telegram Grid..."):
            try:
                await c.start()
                c.add_event_handler(user_update_handler, events.UserUpdate)
            except Exception as e:
                console.print(f"\n[bold red][!] Connection failed: {e}[/bold red]")
                console.print("If 'database is locked', make sure no other instance is running.")
                return

    # Initial status check
    TARGET_STATUSES = {}
    with console.status("[bold yellow]Scanning Targets..."):
        for target_user in SELECTED_TARGETS:
            try:
                target = await c.get_entity(target_user)
                status = "OFFLINE"
                online_at = "---"
                offline_at = "---"
                duration = "0s"
                
                if isinstance(target.status, UserStatusOnline):
                    status = "ONLINE"
                    online_at = get_local_time().strftime('%I:%M:%S %p')
                    SESSION_STARTS[target_user] = datetime.now(timezone.utc)
                elif isinstance(target.status, UserStatusOffline):
                    if isinstance(target.status.was_online, datetime):
                        offline_at = get_local_time(target.status.was_online).strftime('%I:%M:%S %p')
                
                TARGET_STATUSES[target_user] = {
                    "status": status, 
                    "online_at": online_at, 
                    "offline_at": offline_at, 
                    "duration": duration
                }
            except Exception:
                TARGET_STATUSES[target_user] = {"status": "ERROR", "last_seen": "N/A", "duration": "0s"}

    # Start Live View
    with Live(dashboard.generate_layout(), refresh_per_second=4, screen=True) as live:
        try:
            while True:
                live.update(dashboard.generate_layout())
                await asyncio.sleep(0.5)
                if not c.is_connected():
                    break
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            # We DON'T disconnect here to allow returning to the menu quickly
            # but we clear the screen to restore the menu UI
            pass

def manage_targets():
    while True:
        targets = load_targets()
        os.system('clear' if os.name == 'posix' else 'cls')
        
        target_list = Text("\n").join([Text(f" • {t}", style="cyan") for t in targets])
        console.print(Panel(target_list if targets else "No targets defined.", title="Target Management", border_style="bright_black"))
        
        console.print("\n[1] [bold green]Add[/] Target")
        console.print("[2] [bold red]Remove[/] Target")
        console.print("[0] Back to Menu")
        
        choice = console.input("\n[bold white]Action:[/]> ").strip()
        if choice == '1':
            new_target = console.input("Enter @username or phone: ").strip()
            if new_target:
                if save_target(new_target):
                    console.print(f"[bold green]Added {new_target}[/]")
                else:
                    console.print("[bold yellow]Target already exists.[/]")
            asyncio.run(asyncio.sleep(1))
        elif choice == '2':
            if not targets: continue
            for i, t in enumerate(targets, 1):
                console.print(f"[{i}] {t}")
            idx = console.input("Index to remove: ")
            try:
                idx = int(idx)
                if 1 <= idx <= len(targets):
                    remove_target(targets[idx-1])
                    console.print("[bold red]Removed.[/]")
            except ValueError: pass
            asyncio.run(asyncio.sleep(1))
        elif choice == '0':
            break

def view_logs():
    if not os.path.exists(LOG_FILE):
        console.print("[red]No logs found.[/]")
        return
    with open(LOG_FILE, 'r') as f:
        lines = f.readlines()
        content = "".join(lines[-30:])
        console.print(Panel(content, title="Historical Logs (Last 30)", border_style="bright_black"))
    console.input("\nPress Enter to return...")

async def main_loop():
    while True:
        os.system('clear' if os.name == 'posix' else 'cls')
        
        # Header
        header = Text("\n  TELEGRAM OSINT MONITOR  \n", style="bold white on green")
        console.print(header, justify="center")
        
        menu_items = [
            Panel("[bold cyan]1[/] Start Monitor", border_style="bright_black"),
            Panel("[bold cyan]2[/] Manage Targets", border_style="bright_black"),
            Panel("[bold cyan]3[/] View Logs", border_style="bright_black"),
            Panel("[bold cyan]4[/] API Setup", border_style="bright_black"),
            Panel("[bold red]0[/] Exit", border_style="bright_black"),
        ]
        console.print(Columns(menu_items, equal=True, expand=True))
        
        choice = console.input("\n[bold green]Selection[/]> ").strip()
        
        if choice == '1':
            await run_monitor()
        elif choice == '2':
            manage_targets()
        elif choice == '3':
            view_logs()
        elif choice == '4':
            import setup
            setup.run_setup()
            load_dotenv(override=True)
            global API_ID, API_HASH, TIMEZONE_OFFSET
            API_ID = os.getenv('API_ID')
            API_HASH = os.getenv('API_HASH')
            TIMEZONE_OFFSET = int(os.getenv('TIMEZONE_OFFSET', 7))
        elif choice == '0':
            if client and client.is_connected():
                await client.disconnect()
            break

async def cleanup():
    if client and client.is_connected():
        await client.disconnect()

if __name__ == '__main__':
    # Add signal handler for cleaner exit
    def handle_exit(signum, frame):
        console.print("\n[bold red]Terminating...[/]")
        # Since we are in a signal handler, we can't easily await cleanup
        # but the main loop catch will handle the final disconnect if possible
        sys.exit(0)

    signal.signal(signal.SIGTERM, handle_exit)

    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        # Final cleanup before exit
        if client:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            if client.is_connected():
                loop.run_until_complete(client.disconnect())
        console.print("\n[bold white]Exited cleanly.[/]")
