from dotenv import load_dotenv
from imagekitio import ImageKit
import os


load_dotenv()

print(os.getenv("IMAGEKIT_PRIVATE_KEY"))
print(os.getenv("IMAGEKIT_PUBLIC_KEY"))
print(os.getenv("IMAGEKIT_URL"))


def get_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value

imagekit = ImageKit()

imagekit.private_key = get_env("IMAGEKIT_PRIVATE_KEY")
imagekit.public_key = get_env("IMAGEKIT_PUBLIC_KEY")
imagekit.url_endpoint = get_env("IMAGEKIT_URL")
