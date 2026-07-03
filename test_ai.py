from ai.image_match import compare_images

score = compare_images(
    "uploads/lost/test1.jpg",
    "uploads/found/test2.jpg"
)

print("Similarity =", score)