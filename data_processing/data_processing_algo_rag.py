import pandas as pd
import torch
import faiss
import numpy as np
import pickle
import os
import re
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from sentence_transformers import SentenceTransformer

# загрузка данных
df = pd.read_csv("/content/leetcode_all_problems_fast.csv")
print(f"всего в датафрейме {len(df)} строк")

# очистка текста
def clean_text(text):
    """Очистка текста"""
    if not text or pd.isna(text):
        return ""
    text = str(text)
    text = text.replace('\\n', ' ').replace('\\t', ' ')
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# формирование чанков
chunks = []
skipped = 0

for idx, row in df.iterrows():
    title = clean_text(row.get('Название', ''))
    difficulty = clean_text(row.get('Сложность', ''))
    description = clean_text(row.get('Условие_задачи', ''))
    code = clean_text(row.get('Решение_и_объяснение', ''))

    if not title or not description:
        skipped += 1
        continue

    text = f"Задача: {title}. Сложность: {difficulty}. Условие: {description}. Решение: {code}"

    for i in range(0, len(text), 400):
        chunk = text[i:i + 400]
        if len(chunk) > 50:
            chunks.append({
                'text': chunk,
                'title': title,
                'difficulty': difficulty
            })

print(f"Всего {len(chunks)} чанков")

# создание эмбеддингов
model_name = "BAAI/bge-m3"
device = 'cuda' if torch.cuda.is_available() else 'cpu'
model_kwargs = {'device': device}
encode_kwargs = {'normalize_embeddings': True, 'batch_size': 32}

embeddings_model = HuggingFaceBgeEmbeddings(
    model_name=model_name,
    model_kwargs=model_kwargs,
    encode_kwargs=encode_kwargs,
)

print(f"Модель: {model_name}")

# генерация эмбеддингов
texts = [c['text'] for c in chunks]
print(f"   Генерация эмбеддингов для {len(texts)} чанков...")
embeddings = embeddings_model.embed_documents(texts)
embeddings = np.array(embeddings, dtype=np.float32)

print(f"Эмбеддинги: {embeddings.shape}")

# faiss
index = faiss.IndexFlatL2(embeddings.shape[1])
index.add(embeddings)

print(f"Размерность faiss: {embeddings.shape[1]}")

# созранение бд
os.makedirs("./rag_db_bge", exist_ok=True)

# сохранение FAISS индекса
faiss.write_index(index, "./rag_db_bge/faiss.index")

# Сохранение чанков
with open("./rag_db_bge/chunks.pkl", 'wb') as f:
    pickle.dump(chunks, f)

# сохранение конфигов
config = {
    'model_name': model_name,
    'embedding_dim': embeddings.shape[1],
    'num_chunks': len(chunks)
}
with open("./rag_db_bge/config.pkl", 'wb') as f:
    pickle.dump(config, f)

print("База сохранена в ./rag_db_bge")

