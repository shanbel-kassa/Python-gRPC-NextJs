import csv
import random
from datetime import datetime, timedelta

# === CONFIGURATION ===
output_file = "sales_data_5m.csv"
num_rows = 50000
    
departments = ["Electronics", "Clothing", "Books", "Home", "Toys", "Sports"]
start_date = datetime(2023, 1, 1)
end_date = datetime(2023, 12, 31)
date_range = (end_date - start_date).days

# === GENERATE & WRITE ===
with open(output_file, mode="w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["Department Name", "Date", "Number of Sales"])  # header

    for _ in range(num_rows):
        department = random.choice(departments)
        date = start_date + timedelta(days=random.randint(0, date_range))
        sales = random.randint(10, 2000)
        writer.writerow([department, date.strftime("%Y-%m-%d"), sales])

