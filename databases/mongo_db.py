from pymongo import MongoClient
import os
import dotenv

dotenv.load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)

db = client["prismia"]

resumes_collection = db["resumes"]
jobs_collection = db["jobs"]
candidates_collection = db["candidates"]
interviews_collection = db["interviews"]
screenings_collection = db["screenings"]
