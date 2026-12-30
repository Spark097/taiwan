"""从 raw/ 一键重建 web/packs/taiwan/data/hexes.json：python -I pipeline/build.py"""
import importlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I 模式不会自动加入脚本目录

STEPS = ["01_boundaries", "02_grid", "03_terrain", "04_population", "05_income", "06_export", "07_basemap", "08_election", "09_districts", "10_history", "11_ballots", "12_ages"]

if __name__ == "__main__":
    for step in STEPS:
        t = time.time()
        print(f"[{step}]", flush=True)
        importlib.import_module(step).main()
        print(f"  {time.time() - t:.1f}s", flush=True)
