import sys
from pathlib import Path
from PIL import Image, ImageOps

def invert_image(image_path):
    image_path = Path(image_path.strip('"'))

    img = Image.open(image_path)

    if img.mode == 'RGBA':
        r, g, b, a = img.split()
        rgb_image = Image.merge('RGB', (r, g, b))
        inverted_rgb = ImageOps.invert(rgb_image)
        r2, g2, b2 = inverted_rgb.split()
        inverted_image = Image.merge('RGBA', (r2, g2, b2, a))
    else:
        inverted_image = ImageOps.invert(img)

    output_path = image_path.with_name(f"{image_path.stem}_inverted{image_path.suffix}")
    inverted_image.save(output_path, format=img.format)

    print(f"Inverted image saved to: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Drag and drop an image file onto this script to invert it.")
    else:
        invert_image(sys.argv[1])