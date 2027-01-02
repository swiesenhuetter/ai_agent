
from ollama import Client
import numpy as np

# Point to your Linux server on port 11434
client = Client(host="http://linux-er939:11434")  # or "http://<LINUX_IP>:11434"

texts = [
    "Hello world",
    "achse des boesen",
    "die internationale erkaempft das menschenrecht",
    "0x4F 0xA2 0x00 0xFF 0x1B 0x8E 0xC4 0x99",
    "The temperature in Zurich is 8°C",
    "It's cold in Zurich right now",
    "The weather in Zurich is chilly"
]

# Calls bge-m3 on your Linux AMD GPU and returns vectors to Windows
response = client.embed(model="bge-m3", input=texts)
vectors = np.array(response["embeddings"], dtype=np.float32)

print("Shape:", vectors.shape)  # (3, 1024)

# 2. Verify L2 norms (Ollama returns normalized vectors, length = 1.0)
norms = np.linalg.norm(vectors, axis=1)
print("Vector shape:", vectors.shape)
print("L2 Norms:", norms)

# 3. Compute pairwise Cosine Similarity matrix via matrix multiplication (V @ V.T)
# Because norms are 1.0, dot product == cosine similarity
cos_sim = vectors @ vectors.T

# 4. Cosine Distance = 1 - Cosine Similarity (0 = identical, 1 = orthogonal, 2 = opposite)
cos_dist = 1.0 - cos_sim

print("\n--- Cosine Similarity ---")
print(np.round(cos_sim, 4))

print("\n--- Cosine Distance (1 - sim) ---")
print(np.round(cos_dist, 4))
