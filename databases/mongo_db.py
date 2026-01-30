from pymongo import MongoClient
import os
import dotenv

dotenv.load_dotenv()
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
client = MongoClient(MONGO_URI)

# DB and collections
db = client["prismia"]
agent_collection = db["agents_configs"]

print(agent_collection.count_documents({}))
