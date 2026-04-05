import os

def run_setup():
    print("--- Telegram OSINT Monitor Setup ---")
    print("You can get your API ID and Hash from: https://my.telegram.org/apps")
    
    api_id = input("\nEnter your API_ID (e.g., 12345678): ").strip()
    api_hash = input("Enter your API_HASH: ").strip()
    
    # Optional settings
    timezone_offset = input("Enter Timezone Offset from UTC (default +7 for Barnaul): ").strip()
    if not timezone_offset:
        timezone_offset = "7"
        
    with open('.env', 'w') as f:
        f.write(f"API_ID={api_id}\n")
        f.write(f"API_HASH={api_hash}\n")
        f.write(f"TIMEZONE_OFFSET={timezone_offset}\n")
    
    print("\n[+] SUCCESS: Configuration saved to .env")
    print("You can now run 'python3 telegram_monitor.py' to start monitoring.")

if __name__ == "__main__":
    try:
        run_setup()
    except KeyboardInterrupt:
        print("\n[!] Setup cancelled.")
