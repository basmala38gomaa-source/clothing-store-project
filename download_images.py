import urllib.request
import time
from pathlib import Path

images_folder = Path(__file__).parent / "static" / "images"
images_folder.mkdir(parents=True, exist_ok=True)

# Unsplash image IDs
photo_ids = [
    "1521572163474-6864f9cf17ab",
    "1434389677669-e08b4cac3105",
    "1490481651871-ab68de25d43d",
    "1551232864-3f0890e580d9",
    "1598033129183-c4f50c736f10",
    "1596755389378-c31d21fd1273",
    "1483985988355-763728e1935b",
    "1529139574466-a303027c1d8b",
]

products = [
    "tshirt", "jeans", "blouse", "croptop", "tanktop",
    "hoodie", "sweatshirt", "wideleg", "leggings", "joggers",
    "shorts", "skirt", "basic-tshirt", "floral-dress", "mini-skirt",

    "baby-bodysuit", "kids-tshirt", "baby-romper", "denim-jeans",
    "kids-hoodie", "baby-pajamas", "kids-shorts", "girls-dress",
    "boys-shirt", "baby-blanket", "kids-jacket", "kids-leggings",
    "baby-sweater", "kids-skirt", "overalls",

    "mens-tshirt", "polo-shirt", "formal-shirt", "mens-jeans",
    "chino-pants", "jogger-pants", "mens-hoodie",
    "mens-sweatshirt", "leather-jacket", "denim-jacket",
    "formal-suit", "mens-shorts"
]

for i, name in enumerate(products):

    file_path = images_folder / (name + ".jpg")

    if file_path.exists() and file_path.stat().st_size > 1000:
        print("Already exists:", name)
        continue

    photo_id = photo_ids[i % len(photo_ids)]

    url = f"https://images.unsplash.com/photo-{photo_id}?auto=format&fit=crop&w=700&q=80"

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()

        if not data.startswith(b"\xff\xd8"):
            print("Failed:", name, "- Invalid image")
            continue

        file_path.write_bytes(data)

        print("Downloaded:", name)

    except Exception as error:
        print("Failed:", name, error)

    time.sleep(0.5)

print("\nFinished! Check static/images folder.")