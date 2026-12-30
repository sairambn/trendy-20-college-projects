"""Interactive one-click launcher menu for all 20 college projects + Showcase Hub."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
CATALOG = json.load(open(os.path.join(ROOT, "public", "catalog.json"), encoding="utf-8"))


def main() -> None:
    while True:
        print("\n=== TRENDY 20 FINAL-YEAR COLLEGE PROJECTS — LAUNCHER ===")
        for item in CATALOG:
            print(f"  [{item['id']}] {item['title']:22s} | {item['cat']:16s} | Port {item['port']} | ₹{item['price_min']//1000}k–₹{item['price_max']//1000}k")
        print("  [00] Open Master Showcase Hub (Port 8100)")
        print("  [ Q] Quit")
        choice = input("\nSelect project number to launch: ").strip().upper()
        if choice == "Q":
            break
        if choice in ("0", "00"):
            url = "http://127.0.0.1:8100"
            print(f"Launching Showcase Hub at {url} (Ctrl+C to stop)...")
            webbrowser.open(url)
            try:
                subprocess.run([sys.executable, "-m", "http.server", "8100", "--directory", os.path.join(ROOT, "public")])
            except KeyboardInterrupt:
                pass
            continue
        match = next((x for x in CATALOG if x["id"] == choice.zfill(2)), None)
        if not match:
            print("Invalid choice.")
            continue
        proj_dir = os.path.join(ROOT, match["folder"])
        url = f"http://127.0.0.1:{match['port']}"
        print(f"Launching {match['title']} at {url} (Ctrl+C to stop)...")
        webbrowser.open(url)
        try:
            subprocess.run([sys.executable, "-m", "app.server", "--port", str(match["port"])], cwd=proj_dir)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
