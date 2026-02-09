import bson
from sentence_transformers import SentenceTransformer
from databases.mongo_db import db
from utils.json_validation_for_resume import validate_resume_json

model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
# This function takes in the JSON data of a resume, validates it, generates an embedding for the summary, and stores it in MongoDB with a unique resume ID.
def store_resume_embedding(json_data) -> str:
    data = validate_resume_json(json_data)
    print("validated data", data)
    embedding = model.encode(data["summary"])

    result = db.resume_embeddings.insert_one(
        {
            # Generate a unique 24 chars resume ID for the embedding record
            "resume_id": str(bson.ObjectId()),
            "embedding": embedding.tolist()  # Convert numpy array to list for MongoDB
        }
    )

    return "embeddings inserted with oid: " + str(result.inserted_id)
