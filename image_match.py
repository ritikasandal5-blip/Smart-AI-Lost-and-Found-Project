import torch
import numpy as np
from PIL import Image
from torch.nn.functional import cosine_similarity

from ai.clip_model import model, processor


# ----------------------------
# Generate Image Embedding
# ----------------------------

def extract_embedding(image_path):

    image = Image.open(image_path).convert("RGB")

    inputs = processor(images=image, return_tensors="pt")

    with torch.no_grad():
        embedding = model.get_image_features(**inputs)

    embedding = embedding / embedding.norm(dim=-1, keepdim=True)

    return embedding.squeeze().numpy()


# ----------------------------
# Compare Two Embeddings
# ----------------------------

def compare_embeddings(embedding1, embedding2):

    emb1 = torch.tensor(embedding1).unsqueeze(0)
    emb2 = torch.tensor(embedding2).unsqueeze(0)

    score = cosine_similarity(emb1, emb2)

    return float(score)


# ----------------------------
# Compare Two Images Directly
# ----------------------------

def compare_images(image1, image2):

    emb1 = extract_embedding(image1)

    emb2 = extract_embedding(image2)

    similarity = compare_embeddings(emb1, emb2)

    return similarity