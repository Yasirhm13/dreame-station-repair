# Dreame Base Station Pairing & Diagnostic Tool

**Created by YHM**

A standalone Windows desktop utility for diagnosing Dreame robot vacuums (`Dreamehome` cloud accounts) and recovering unpaired or replacement base stations stuck on **`0.0.0`** or blank station versions across compatible same-family units (L20 Ultra `r2253w` / `r2394a`, L40 Ultra, X40 Ultra, X30 Ultra, L10s Ultra, etc.).

Works **100% online via Dreame Cloud** — your PC does not need to be on the same local Wi-Fi network as the robot (as long as the robot itself is online).

## Features (v1.2.0)
- **Universal Dreame Family Parser:** Accurately parses `99.31` (`MCU_VERSION`) and `99.17` (`VERSION`) across 3-field and 4-field firmwares (including models with `speech_ver` and blank `,,` station slots) without misreading `speech_ver` as a paired station.
- **One-Click `Reset Pairing & Re-Pair (0 -> Reset -> 1)`:** Clears stale `AUTO_PAIR` flags (`99.28 = 0`), triggers Station Controller Reset (`99.8 = {"bittest":[17,0]}`) + Clear Warning (`4.3`), and initiates a fresh `AUTO_PAIR = 1` handshake (with `0 -> 2` fallback if still unpaired).
- **Quick `Fix 0.0.0 Pairing (AUTO_PAIR = 1)`:** Automatically cycles `99.28 -> 0` first if stuck at `1` or `2`, then opens `99.28 = 1` while monitoring live MQTT pushes and 2-second property polls.
- **Dreamehome Cloud Login & Auto-Discovery:** Supports regions (`us`, `eu`, `cn`, `ru`, `sg`, `de`, `in`, `tw`, `kr`, `au`), optional Captcha & 2FA verification, and automatic robot selection.
- **Base Station Tank & Sensor Telemetry (`siid=27`):**
  - **Clean Water Tank (`27.1`):** `0` OK · `1` Low / Empty · `2` Not Installed · `3` Checking (distinguishes idle standby vs unpaired dock)
  - **Dirty Water Tank (`27.2`):** `0` OK · `1` Full · `2` Not Installed
  - **Dust Bag (`27.3`):** `0` OK · `1` Full · `2` Not Installed
  - **Detergent Bottle (`27.4`):** `0` OK · `1` Low / Empty · `2` Not Installed
  - **Station OTA (`27.30`):** Displays `N/A (Unsupported)` gracefully when `code=-1`.
- **Firmware / Station OTA Check:** Compares installed `fw_ver`, `mcu_ver`, and `station_ver` (`99.31`) against Dreame Cloud (`device/listV2` + `iotstatus/devOTCInfo`) and `miIO.get_ota_state` / `miIO.get_ota_progress`.
- **Safe Report Export:** **Save Redacted Report** writes timestamped JSON diagnostics with tokens/keys redacted. Passwords are never saved to disk.

## Quick Start (Pairing or Replacing a Same-Family Base Station)
1. Download `DreameStationRepair.exe` from the [Releases](../../releases) page.
2. Unplug the base station for 60 seconds, plug it back in, and put it into pairing mode (e.g. hold **Leave/Dock** and tap **Start/Pause** 5× until the dock LEDs flash white).
3. Place a compatible same-family robot onto the base station charging pins (`Charging = CHARGING`).
4. Open `DreameStationRepair.exe`, sign in with your Dreamehome email/phone, password, and region, and click **Connect & Load Devices**.
5. Click **Reset Pairing & Re-Pair (0 -> Reset -> 1)** (or **Fix 0.0.0 Pairing**) and wait for `Station Version (99.31)` to switch to `(PAIRED)`.

## Build From Source (Windows)
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\build_exe.ps1
```

## Credits & License
- Built by **YHM**.
- Bundles core protocol/type/exception modules (`app_src/dreame/`) from [Tasshack/dreame-vacuum](https://github.com/Tasshack/dreame-vacuum) under the MIT License (see [LICENSE](LICENSE)).
