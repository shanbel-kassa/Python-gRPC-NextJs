import unittest
from pathlib import Path
import csv
import os
from grpc_service.storage import write_totals_csv, STORAGE_DIR # Assuming your func is in storage.py

class TestStorage(unittest.TestCase):

    def test_write_totals_csv(self):
        """Test that the CSV file is correctly created and formatted."""
        test_totals = {
            "Groceries": 150,
            "Electronics": 200,
            "Clothing": 50
        }
        
        # 1. Call the function
        file_id = write_totals_csv(test_totals)
        self.assertIsInstance(file_id, str)
        
        file_path = STORAGE_DIR / f"{file_id}.csv"
        self.assertTrue(file_path.exists())

        # 2. Verify the content of the created file
        with file_path.open("r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        # Expected data (should be sorted by department name)
        expected_rows = [
            ["Department Name", "Total Number of Sales"],
            ["Clothing", "50"],
            ["Electronics", "200"],
            ["Groceries", "150"]
        ]

        self.assertEqual(rows, expected_rows)
        
        # 3. Cleanup the created file
        try:
            os.remove(file_path)
        except OSError as e:
            print(f"Error during cleanup: {e}")
