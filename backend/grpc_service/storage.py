from pathlib import Path
from uuid import uuid4
from typing import Dict
import csv

STORAGE_DIR = Path(__file__).resolve().parent / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

def write_totals_csv(totals: Dict[str, int]) -> str:
    file_id = str(uuid4())
    filename = STORAGE_DIR / f"{file_id}.csv"
    with filename.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Department Name", "Total Number of Sales"])
        for dept, total in sorted(totals.items()):
            writer.writerow([dept, total])
    return file_id
