from pathlib import Path
from PIL import Image, ImageDraw


def make_icon(size: int = 512) -> Image.Image:
    img = Image.new("RGBA", (size, size), (15, 17, 23, 255))
    d = ImageDraw.Draw(img)

    m = size * 0.06
    d.rounded_rectangle(
        [m, m, size - m, size - m],
        radius=size * 0.18,
        fill=(23, 26, 35, 255),
        outline=(38, 42, 55, 255),
        width=max(1, size // 64),
    )

    dx, dy = size * 0.26, size * 0.20
    dw, dh = size * 0.44, size * 0.58
    d.rounded_rectangle(
        [dx, dy, dx + dw, dy + dh],
        radius=size * 0.045,
        fill=(11, 13, 19, 255),
        outline=(110, 168, 254, 255),
        width=max(2, size // 44),
    )

    lc = (152, 160, 184, 255)
    lw = max(2, size // 64)
    for i in range(4):
        y = dy + dh * (0.18 + i * 0.16)
        d.line(
            [dx + dw * 0.14, y, dx + dw * 0.86 - i * size * 0.04, y],
            fill=lc, width=lw,
        )

    cx, cy = size * 0.70, size * 0.72
    r = size * 0.14
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(74, 222, 128, 255))
    pts = [
        (cx - r * 0.50, cy),
        (cx - r * 0.10, cy + r * 0.42),
        (cx + r * 0.55, cy - r * 0.35),
    ]
    d.line(pts, fill=(15, 17, 23, 255), width=max(3, size // 28), joint="curve")

    return img


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "assets"
    out.mkdir(exist_ok=True)
    img = make_icon(512)
    img.save(out / "icon.png")
    img.save(
        out / "icon.ico",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"Iconos generados en {out}")


if __name__ == "__main__":
    main()