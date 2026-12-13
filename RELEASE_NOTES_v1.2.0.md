# Dreame Base Station Pairing & Diagnostic Tool v1.2.0

**By YHM**

### Highlights in v1.2.0
- **Universal Dreame Family Parser:** Supports 3-field and 4-field `VERSION (99.17)` / `MCU_VERSION (99.31)` strings across L20 Ultra (`r2253w`, `r2394a`), L40 Ultra, X40 Ultra, X30 Ultra, and L10s series — accurately flagging blank `,,` station slots as `Blank / Missing (UNPAIRED)` instead of `speech_ver`, with uniform tile widths.
- **One-Click `Reset Pairing & Re-Pair (0 -> Reset -> 1)`:** Automatically clears stale `AUTO_PAIR` state (`99.28 = 0`), executes Station Controller Reset (`99.8 = {"bittest":[17,0]}`) + Clear Warning (`4.3`), and triggers a fresh `AUTO_PAIR = 1` handshake (with `0 -> 2` fallback).
- **Refined `siid=27` & OTA Cards:** Context-aware Clean Water Tank (`27.1 = 3` idle checking vs unpaired), `Dirty Water Tank (27.2)`, `Dust Bag (27.3)`, `Detergent Bottle (27.4)`, and `Station OTA (27.30)` (`N/A (Unsupported)` when `code=-1`).
- **Online Cloud Operation:** Works over Dreame Cloud using only your Dreamehome email/phone, password, and region — no local LAN connection required.

### Download & Verification
- **Windows x64 Portable Executable:** `DreameStationRepair.exe` (25.13 MB)
- **SHA-256:** `E8B1F029839E2B9C4F4FBD8D3E09A4A1A8A3AFDDFDEB69850434490C1D344598`

*(Note: If Windows SmartScreen warns on an unsigned executable, select **More info -> Run anyway**.)*
