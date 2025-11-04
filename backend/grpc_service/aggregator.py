from typing import Dict
import csv

class StreamingCSVAggregator:
    """Incrementally parse incoming bytes and aggregate Number of Sales per Department."""

    def __init__(self) -> None:
        self._buffer = ""
        self.totals: Dict[str, int] = {}
        self._seen_header = False
        self.rows_processed = 0 

    def _process_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        reader = csv.reader([line])
        for row in reader:
            if not row:
                continue
            if not self._seen_header:
                lower = [c.lower() for c in row]
                if any("department" in c for c in lower) or any("number of sales" in c for c in lower):
                    self._seen_header = True
                    return
            try:
                dept = row[0].strip()
                num_sales = int(row[2])
                self.rows_processed += 1
            except (IndexError, ValueError):
                return
            self.totals[dept] = self.totals.get(dept, 0) + num_sales

    def feed_bytes(self, chunk: bytes, encoding: str = "utf-8") -> None:
        text = chunk.decode(encoding, errors="replace")
        data = self._buffer + text
        lines = data.split("\n")
        for line in lines[:-1]:
            self._process_line(line)
        self._buffer = lines[-1]

    def finalize(self) -> None:
        if self._buffer:
            self._process_line(self._buffer)
            self._buffer = ""

    def get_totals(self) -> Dict[str, int]:
        return dict(self.totals)
