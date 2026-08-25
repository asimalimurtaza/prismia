from pymongo import MongoClient
from app.core.config import settings

client = MongoClient(settings.MONGO_URI)
db = client["prismia"]

resumes_collection = db["resumes"]
jobs_collection = db["jobs"]
candidates_collection = db["candidates"]
interviews_collection = db["interviews"]
screenings_collection = db["screenings"]
employees_collection = db["employees"]
