from pymongo import MongoClient
import os
import dotenv

dotenv.load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)

db = client["prismia"]