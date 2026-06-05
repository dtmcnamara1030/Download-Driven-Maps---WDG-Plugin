## I have no idea what im doing just note that :)

# Driven Maps Downloader — WatchDogsGo Plugin

An on-demand offline map downloader plugin for the `WatchDogsGo` game on the ClockworkPi uConsole.

This plugin scans your historical wardriven logs, extracts all GPS coordinates where WIFI networks (SSIDs) were successfully captured, and downloads Stadia Map tiles for those exact routes at zoom levels 12, 13, and 14. 

To prevent scanning from getting slower as you log more sessions, the plugin uses **incremental caching**—only new or updated CSV logs are parsed on subsequent runs, making the scan process take less than 5 milliseconds.

---

## Features
* **Zero Core Impact**: Leaves the stock `SYSTEM > Download Map` button intact (which downloads a 10km radius around your current position).
* **Incremental Scanning**: Caches scanned file stats in `maps/downloader_state.json` so you only read new drives.
* **Polite Throttling**: Downloads tiles with a polite 60ms sleep throttle to comply with the Stadia Maps free tier.
* **Real-time Logs**: Prints download progress percentages directly to the full-screen overlay and the game's scrolling terminal log.

---

## Prerequisites
1. **WatchDogsGo Game**: Installed and running on your uConsole.
2. **Stadia Maps API Key**: Sign up for a free developer account at [Stadia Maps](https://stadiamaps.com/).
3. **Existing Drive Logs**: You must have at least one session containing a `wardriving.csv` log under your `loot/` directory.

---

## Installation

### 1. Back up the Stock Tile Manager
Open a terminal on your uConsole, navigate to your `WatchDogsGo` directory, and back up your original file:
```bash
cp watchdogs/tile_manager.py watchdogs/tile_manager.py.bak
```

### 2. Download and Place the Files
Copy the two files from this repository into their corresponding locations:
* Place **`tile_manager.py`** inside the `watchdogs/` directory:
  `WatchDogsGo/watchdogs/tile_manager.py`
* Place **`map_downloader.py`** inside the `plugins/` directory:
  `WatchDogsGo/plugins/map_downloader.py`

*Alternatively, you can fetch them directly onto your uConsole using `wget`:*
```bash
wget -O watchdogs/tile_manager.py https://raw.githubusercontent.com/dtmcnamara1030/Download-Driven-Maps---WDG-Plugin/main/tile_manager.py
wget -O plugins/map_downloader.py https://raw.githubusercontent.com/dtmcnamara1030/Download-Driven-Maps---WDG-Plugin/main/map_downloader.py
```

### 3. Add your Stadia Maps API Key
Add your key to the `secrets.conf` file in the root of your `WatchDogsGo` directory:
```conf
STADIA_API_KEY=your_actual_api_key_here
```

---

## How to Use

1. Launch the game using your normal run script:
   ```bash
   sudo ./run.sh
   ```
2. Navigate to the **PLUGINS** category on the menu.
3. Select **Download Driven Maps**.
4. Choose your scan mode:
   * Press **`[ENTER]`** to run a **Scan New (Incremental)** pass: scans only newly added/modified drive files and downloads tiles for only those new routes (runs in milliseconds).
   * Press **`[A]`** to run a **Scan All (Full/Repair)** pass: re-scans all files, re-calculates all coordinates, and checks/downloads any missing tiles to repair your offline map layer.
5. You can press **`[ESC]`** at any time to cancel or return to the main menu. The download will continue in the background and log progress to the console.

---

## How to Revert to Stock
If you ever want to uninstall the plugin and restore the stock game behavior:
```bash
rm plugins/map_downloader.py
mv watchdogs/tile_manager.py.bak watchdogs/tile_manager.py
```
