# data/qr_generator.py — Generate QR codes for policy URLs

import qrcode
import io
from PIL import Image


def generate_qr_png(data: str, box_size: int = 8, border: int = 2) -> bytes:
    """
    Generates a QR code PNG for the given data (URL or text).
    Returns raw PNG bytes suitable for embedding in PDF or displaying in Streamlit.
    """
    qr = qrcode.QRCode(
        version=None,  # auto-fit
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1e293b", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def generate_qr_pil(data: str, box_size: int = 8, border: int = 2) -> Image.Image:
    """Same as generate_qr_png but returns a PIL Image (useful for reportlab embedding)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="#1e293b", back_color="white").convert("RGB")


if __name__ == "__main__":
    # Test
    png_bytes = generate_qr_png("https://www.netflix.com/privacy")
    with open("/tmp/test_qr.png", "wb") as f:
        f.write(png_bytes)
    print(f"Generated QR code: {len(png_bytes)} bytes")
