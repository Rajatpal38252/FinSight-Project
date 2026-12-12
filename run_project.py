"""
run_project.py
--------------
Master orchestration script for FinSight — Personal Finance Analytics.
Executes all pipeline stages sequentially using relative paths:
    1. Synthetic dataset generation  (src/01_generate_data.py)
    2. Data cleaning & audit logging (src/02_clean_data.py)
    3. SQLite loading & SQL analysis (src/03_load_sql.py)
    4. KPI calculation & charts      (src/04_analysis_charts.py)
    5. Automated pipeline tests      (tests/test_pipeline.py)

Usage:
    python run_project.py
"""

from pathlib import Path
import subprocess
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent

STAGES = [
    ("Stage 1: Synthetic Dataset Generation", PROJECT_ROOT / "src" / "01_generate_data.py"),
    ("Stage 2: Data Cleaning & Quality Audit", PROJECT_ROOT / "src" / "02_clean_data.py"),
    ("Stage 3: SQLite Loading & SQL Analysis", PROJECT_ROOT / "src" / "03_load_sql.py"),
    ("Stage 4: KPI Calculation & Chart Generation", PROJECT_ROOT / "src" / "04_analysis_charts.py"),
    ("Stage 5: Automated Pipeline Validation", PROJECT_ROOT / "tests" / "test_pipeline.py"),
]


def main() -> None:
    overall_start = time.perf_counter()
    print("=" * 72)
    print("  FinSight — Personal Finance Analytics | Full Pipeline Runner")
    print("=" * 72)

    for label, script_path in STAGES:
        print(f"\n>>> {label} ({script_path.relative_to(PROJECT_ROOT)})")
        print("-" * 72)
        t0 = time.perf_counter()
        result = subprocess.run([sys.executable, str(script_path)], cwd=PROJECT_ROOT)
        elapsed = time.perf_counter() - t0
        if result.returncode != 0:
            print(f"\n[ERROR] {label} failed with exit code {result.returncode}.")
            sys.exit(result.returncode)
        print(f"[OK] Completed in {elapsed:.2f}s")

    total_elapsed = time.perf_counter() - overall_start
    print("\n" + "=" * 72)
    print(f"  ALL STAGES COMPLETED SUCCESSFULLY in {total_elapsed:.2f}s")
    print("=" * 72)


if __name__ == "__main__":
    main()
