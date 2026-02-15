import bson
from sentence_transformers import SentenceTransformer
from databases.mongo_db import db
from utils.json_validation_for_resume import validate_resume_json

model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
# This function takes in the JSON data of a resume, validates it, generates an embedding for the summary, and stores it in MongoDB with a unique resume ID.
def store_resume_embedding(json_data, email) -> str:
    data = validate_resume_json(json_data)
    print("validated data", data)
    embedding = model.encode(data["summary"])

    #update resume metadata record with embedding and candidate email. We are using update_one with upsert=True to create a new record if it doesn't exist, or update the existing one if it does. The resume_id is generated as a unique 24-character string using bson.ObjectId(), which is suitable for MongoDB.
    #we will use email to find the record in mongo top update
    result = db.resumes.update_one(
        {"received_from": email},
        {"$set": {
            "embedding": embedding.tolist(),  # Convert numpy array to list for MongoDB storage
            "resume_id": str(bson.ObjectId()),  # Generate a unique resume ID
            "updated_at": bson.datetime.datetime.utcnow()  # Add/update timestamp
        }},
        upsert=True
    )
    return "embeddings inserted with oid: " + str(result.resume_id)
