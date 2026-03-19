import os

# без этого вылетает на маке (конфликт openmp библиотек)
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import pickle
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

# пути к файлам индекса
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(BASE_DIR, "data_processing", "faiss.index")
CHUNKS_PATH = os.path.join(BASE_DIR, "data_processing", "chunks.pkl")
MODEL_NAME = "BAAI/bge-m3"


class Retriever:
    def __init__(self):
        # проверяем что файлы вообще есть
        if not os.path.exists(INDEX_PATH) or not os.path.exists(CHUNKS_PATH):
            print("индекс не найден, работаем без rag")
            self.model = None
            self.index = None
            self.chunks = []
            return

        print("загружаю модель...")
        self.model = SentenceTransformer(MODEL_NAME)

        print("загружаю faiss индекс...")
        self.index = faiss.read_index(INDEX_PATH)

        with open(CHUNKS_PATH, "rb") as f:
            self.chunks = pickle.load(f)

        print(f"готово, чанков в индексе: {len(self.chunks)}")

    def retrieve(self, query, k=5):
        if self.index is None:
            return []

        # получаем эмбеддинг запроса
        embedding = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)
        embedding = np.array(embedding, dtype="float32")

        # ищем топ-k похожих чанков
        distances, indices = self.index.search(embedding, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if 0 <= idx < len(self.chunks):
                chunk = dict(self.chunks[idx])
                chunk["similarity"] = float(1 / (1 + dist))
                results.append(chunk)

        return results


# синглтон чтобы не загружать модель каждый раз
_retriever = None


def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
