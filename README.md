# 🛰️ Telegram OSINT Monitor v2.1

A professional, real-time Terminal User Interface (TUI) for monitoring Telegram user activity. This tool is designed for OSINT researchers and security professionals who need to track online/offline patterns with high precision.

---


## ✨ Features

- 🟢 **Real-Time Dashboards**: Track multiple targets simultaneously with a sleek `rich`-powered TUI.
- 📊 **Session Analytics**: Automatically calculates and logs the duration of each online session.
- 📝 **Historical Logging**: Persistent logs stored in `telegram_status_log.txt` for post-event analysis.
- 🎯 **Target Management**: Easily add or remove targets (@usernames or phone numbers) via the interactive menu.
- ⚙️ **Automated Setup**: Built-in API configuration wizard to get you up and running in seconds.
- 🛡️ **Stealthy & Efficient**: Uses the Telethon library for robust, asynchronous interaction with the Telegram API.

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/telegram-osint-monitor.git
cd telegram-osint-monitor
```

### 2. Setup Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configuration
You will need a Telegram **API ID** and **API Hash**. You can get these from [my.telegram.org](https://my.telegram.org/apps).

Run the setup wizard:
```bash
python3 setup.py
```

## 🛠️ Usage

Simply run the main script to launch the interactive menu:

```bash
python3 telegram_monitor.py
```

### Menu Options:
1. **Start Monitor**: Begins tracking the online status of your targets.
2. **Manage Targets**: Add or remove targets from your watchlist.
3. **View Logs**: Review the last 30 historical log entries.
4. **API Setup**: Re-configure your Telegram API credentials.

## ⚠️ Ethical & Legal Disclaimer

> [!WARNING]
> This tool is intended for **legitimate OSINT research, security auditing, and educational purposes only**. 
> - **Privacy**: Respect the privacy of others. Do not use this tool for harassment or stalking.
> - **Compliance**: Ensure your use case complies with Telegram's [Terms of Service](https://telegram.org/tos).
> - **Liability**: The developer assumes no liability for misuse or damage caused by this tool.

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.

---
*Built with ❤️ for the OSINT community.*
