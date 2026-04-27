from mongoengine import connect # type: ignore
from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

def connect_db():
    connect(
        db="prismia",
        host=MONGO_URI,
        alias="hr_db"     
    )
    print("✓ Mongoengine connected to prismia")