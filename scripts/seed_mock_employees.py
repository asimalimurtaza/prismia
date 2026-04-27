import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tools.hr_onboarding.internal.mock_employees import MOCK_EMPLOYEES  # ← fixed
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
employees_col = client["prismia"]["employees"]

def seed():
    for emp in MOCK_EMPLOYEES:
        existing = employees_col.find_one({"_id": emp["_id"]})
        if not existing:
            employees_col.insert_one(emp)
            print(f"✓ Inserted: {emp['full_name']}")
        else:
            print(f"  Skipped (already exists): {emp['full_name']}")

if __name__ == "__main__":
    seed()