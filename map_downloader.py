import threading
from pathlib import Path
import csv
import json
import time

from plugins.plugin_base import PluginBase, PluginMenuItem
from watchdogs.tile_manager import download_tiles_for_points

class MapDownloader(PluginBase):
    NAME = "Driven Maps Downloader"
    VERSION = "1.0"
    AUTHOR = "Antigravity"
    
    def __init__(self):
        super().__init__()
        self.has_overlay = True
        self.overlay_active = False
        self._downloading = False
        self._log: list[tuple[str, int]] = []
        self._cancel_download = False
        
    def menu_items(self) -> list[PluginMenuItem]:
        return [
            PluginMenuItem("m", "Download Driven Maps", "open_overlay"),
        ]
        
    def open_overlay(self):
        self.overlay_active = True
        self._log.clear()
        self._log_add("Press [ENTER] to start downloading", 3)
        self._log_add("Press [ESC] to go back", 13)
        
    def _log_add(self, text: str, color: int = 13):
        self._log.append((text, color))
        if len(self._log) > 50:
            self._log = self._log[-50:]
        self.term(f"[Map] {text}")
        
    def on_update(self) -> None:
        if not self.overlay_active:
            return
        import pyxel
        
        if pyxel.btnp(pyxel.KEY_ESCAPE):
            if self._downloading:
                self._cancel_download = True
                self._log_add("Cancelling download...", 10)
            else:
                self.overlay_active = False
                if self.app:
                    self.app._esc_consumed_frame = pyxel.frame_count
            return
            
        if pyxel.btnp(pyxel.KEY_RETURN):
            if not self._downloading:
                self._downloading = True
                self._cancel_download = False
                threading.Thread(target=self._run_download, daemon=True).start()
            else:
                self._log_add("Download already in progress!", 10)
                
    def draw(self, x: int, y: int, w: int, h: int) -> None:
        if not self.overlay_active:
            return
        import pyxel
        
        pyxel.rect(0, 0, w, h, 0)
        
        # Title bar
        pyxel.rect(0, 0, w, 12, 1)
        pyxel.text(4, 3, "DRIVEN MAPS DOWNLOADER", 10)
        
        # Draw logs
        cy = 20
        max_lines = (h - 40) // 8
        for text, color in self._log[-max_lines:]:
            pyxel.text(10, cy, text[:64], color)
            cy += 8
            
        # Draw status / actions at bottom
        if self._downloading:
            pyxel.text(10, h - 14, "[ESC] Cancel download", 10)
        else:
            pyxel.text(10, h - 14, "[ENTER] Start Download   [ESC] Exit", 13)
            
    def _get_driven_points(self) -> list[tuple[float, float]]:
        if not self.app or not self.app.loot:
            return []
            
        loot_dir = Path(self.app.loot._base)
        if not loot_dir.is_dir():
            return []
            
        maps_dir = Path(self.app._app_dir) / "maps"
        state_file = maps_dir / "downloader_state.json"
        
        # Load state
        state = {"scanned_files": {}, "coordinates": []}
        if state_file.is_file():
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
            except Exception:
                pass
                
        scanned_files = state.get("scanned_files", {})
        coordinates = state.get("coordinates", [])
        
        # Find all wardriving.csv files
        self._log_add("Checking loot logs for new drives...", 3)
        csv_files = list(loot_dir.rglob("wardriving.csv"))
        
        new_coords = []
        new_scanned_files = {}
        files_scanned_count = 0
        
        for fpath in csv_files:
            try:
                # Get relative path key
                rel_path = str(fpath.relative_to(self.app.loot._base.parent))
            except Exception:
                rel_path = str(fpath)
                
            try:
                stat = fpath.stat()
                mtime = stat.st_mtime
                size = stat.st_size
                
                # Check cache
                cached = scanned_files.get(rel_path)
                if cached and cached.get("mtime") == mtime and cached.get("size") == size:
                    # Unchanged, keep it in the new scanned files
                    new_scanned_files[rel_path] = cached
                    continue
                
                # Scan/re-scan the file
                files_scanned_count += 1
                self._log_add(f"Scanning {fpath.name}...", 13)
                with open(fpath, "r", encoding="utf-8", newline="") as fh:
                    fh.readline() # Skip Wigle pre-header
                    reader = csv.reader(fh)
                    next(reader, None) # Skip header
                    for row in reader:
                        if len(row) < 8:
                            continue
                        try:
                            lat = float(row[6]) if row[6] else 0.0
                            lon = float(row[7]) if row[7] else 0.0
                            if lat != 0.0 and lon != 0.0 and -90 <= lat <= 90 and -180 <= lon <= 180:
                                new_coords.append([lat, lon])
                        except ValueError:
                            continue
                
                new_scanned_files[rel_path] = {"mtime": mtime, "size": size}
            except Exception as e:
                self._log_add(f"Error reading {fpath.name}: {e}", 10)
                
        # Merge coordinates, keeping unique values
        unique_coords = set(tuple(pt) for pt in coordinates)
        unique_coords.update(tuple(pt) for pt in new_coords)
        
        coordinates = [list(pt) for pt in unique_coords]
        
        # Save updated state
        state["scanned_files"] = new_scanned_files
        state["coordinates"] = coordinates
        
        try:
            maps_dir.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        except Exception as e:
            self._log_add(f"Could not save state: {e}", 10)
            
        self._log_add(f"Scan complete. {files_scanned_count} new/updated files scanned.", 11)
        return [tuple(pt) for pt in coordinates]
        
    def _run_download(self):
        try:
            points = self._get_driven_points()
            if not points:
                self._log_add("No SSID coordinates found in loot!", 10)
                self._downloading = False
                return
                
            self._log_add(f"Found {len(points)} unique SSID points.", 11)
            
            maps_dir = Path(self.app._app_dir) / "maps"
            
            def cb(pct, msg):
                if self._cancel_download:
                    raise InterruptedError("cancelled")
                # Throttle UI logs slightly to avoid cluttering pyxel screen
                if pct % 10 < 1 or pct >= 99:
                    self._log_add(f"{pct:.0f}% — {msg}", 11)
                
            manifest = download_tiles_for_points(points, maps_dir, callback=cb)
            
            # Reload renderer in app if active
            if self.app and self.app.tile_renderer:
                self.app.tile_renderer.reload_manifest()
                
            self._log_add(f"Download complete! {manifest['tile_count']} tiles total.", 11)
            self.msg(f"[Map] Downloader complete", 11)
            
        except InterruptedError:
            self._log_add("Download cancelled.", 10)
        except Exception as e:
            self._log_add(f"Worker Error: {e}", 10)
        finally:
            self._downloading = False
            self._cancel_download = False
