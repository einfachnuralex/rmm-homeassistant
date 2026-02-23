# RMM Home Assistant Integration

HACS-compatible Home Assistant integration for the [RMM Remote Management System](https://github.com/your-user/rmm).

## Features

- **Online/Offline status** per client (binary sensor)
- **Uptime, Load (5 min), OS, Architecture, Last Contact** per client (sensors)
- **Custom command buttons** – configure shell commands once, get a button for every client

## Installation via HACS

1. In HACS, go to **Integrations → Custom repositories**
2. Add the URL of this repository and select category **Integration**
3. Install **RMM**
4. Restart Home Assistant

## Setup

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **RMM**
3. Enter your server URL and API key

## Adding Custom Commands

1. Go to **Settings → Devices & Services**
2. Click **Configure** on the RMM integration
3. Select **Add new command**
4. Enter a name (e.g. `Reboot`) and a shell command (e.g. `sudo reboot`)

Each command creates one button per known client. Buttons are only available when the client is online.

## Entities per Client

| Entity | Type | Description |
|---|---|---|
| `{client_id} Online` | binary_sensor | Online/Offline status |
| `{client_id} Uptime` | sensor | Host uptime in seconds |
| `{client_id} Load (5 min)` | sensor | 5-minute load average |
| `{client_id} OS` | sensor | Operating system |
| `{client_id} Architecture` | sensor | CPU architecture |
| `{client_id} Last Contact` | sensor | Timestamp of last heartbeat |
| `{client_id} – {command name}` | button | Execute custom command |
