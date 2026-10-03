"""
Generates a multi-resolution Windows Icon (.ico) for Pathfinder 2e Character Forge
Contains 256x256, 128x128, 64x64, 48x48, 32x32, and 16x16 icon sizes.
"""
from PIL import Image, ImageDraw, ImageFont
import os
import math

def create_icon():
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Coordinates for a classic heraldic shield
    # Top-left, top-right, right drop, bottom point, left rise
    pts = [
        (32, 28),
        (224, 28),
        (228, 120),
        (128, 236),
        (28, 120)
    ]

    # Outer glow / shadow
    shadow_pts = [(x, y + 4) for x, y in pts]
    draw.polygon(shadow_pts, fill=(15, 17, 26, 180))

    # Outer Shield Border (Burnished Gold)
    draw.polygon(pts, fill=(217, 119, 6, 255), outline=(245, 158, 11, 255))

    # Inner Shield (Dark Slate Realm)
    inner_pts = [
        (44, 40),
        (212, 40),
        (214, 116),
        (128, 218),
        (42, 116)
    ]
    draw.polygon(inner_pts, fill=(26, 28, 42, 255), outline=(245, 158, 11, 200))

    # Center D20 / Diamond Motif
    cx, cy = 128, 118
    r = 54
    # Hexagon outer ring of D20
    hex_pts = []
    for i in range(6):
        angle = math.radians(60 * i - 30)
        hx = cx + r * math.cos(angle)
        hy = cy + r * math.sin(angle)
        hex_pts.append((hx, hy))

    draw.polygon(hex_pts, fill=(35, 38, 58, 255), outline=(251, 191, 36, 255))

    # Inward facets of D20 (inner triangle)
    tri_pts = []
    for i in range(3):
        angle = math.radians(120 * i - 90)
        tx = cx + (r * 0.7) * math.cos(angle)
        ty = cy + (r * 0.7) * math.sin(angle)
        tri_pts.append((tx, ty))

    draw.polygon(tri_pts, fill=(245, 158, 11, 230), outline=(254, 240, 138, 255))

    # Connect triangle points to hexagon vertices
    draw.line([tri_pts[0], hex_pts[4]], fill=(251, 191, 36, 180), width=2)
    draw.line([tri_pts[0], hex_pts[5]], fill=(251, 191, 36, 180), width=2)
    draw.line([tri_pts[1], hex_pts[0]], fill=(251, 191, 36, 180), width=2)
    draw.line([tri_pts[1], hex_pts[1]], fill=(251, 191, 36, 180), width=2)
    draw.line([tri_pts[2], hex_pts[2]], fill=(251, 191, 36, 180), width=2)
    draw.line([tri_pts[2], hex_pts[3]], fill=(251, 191, 36, 180), width=2)

    # Stylized Sword crossing vertically down
    sword_x = 128
    # Blade
    draw.polygon([(sword_x - 3, 48), (sword_x + 3, 48), (sword_x, 190)], fill=(255, 255, 255, 220))
    # Crossguard
    draw.rectangle([sword_x - 14, 52, sword_x + 14, 56], fill=(251, 191, 36, 255))
    # Pommel
    draw.ellipse([sword_x - 4, 38, sword_x + 4, 46], fill=(251, 191, 36, 255))

    # Save multi-size ICO
    out_dir = os.path.join(os.path.dirname(__file__), "..", "installer")
    os.makedirs(out_dir, exist_ok=True)
    ico_path = os.path.join(out_dir, "app.ico")

    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    img.save(ico_path, format="ICO", sizes=sizes)
    print(f"Icon successfully generated at: {ico_path}")

if __name__ == "__main__":
    create_icon()
