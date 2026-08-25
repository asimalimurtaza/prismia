from sentence_transformers import SentenceTransformer
from app.core.config import settings

_model = None


def get_embedding_model():
    global _model
    if _model is None:
        model_name = settings.EMBEDDING_MODEL
        _model = SentenceTransformer(model_name)
    return _model


def embed_text(text: str):
    model = get_embedding_model()
    return model.encode(text).tolist()
