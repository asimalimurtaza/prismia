from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

def check():
    try:
        # use raw pymongo just for the ping check
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        client.admin.command("ping")
        db = client["prismia"]
        print("✓ MongoDB connected successfully")
        print(f"  Database   : {db.name}")
        print(f"  Collections: {db.list_collection_names()}")
        client.close()
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        print("  Make sure MongoDB is running on your system")

if __name__ == "__main__":
    check()