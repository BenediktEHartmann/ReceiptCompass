from __future__ import annotations

import io

import pytest
from PIL import Image, ImageDraw

from app.config import get_settings
from app.receipts import extract_receipt


@pytest.mark.live
def test_live_gemini_receipt_extraction():
    settings = get_settings()
    if not settings.gemini_api_key or settings.gemini_api_key == "your_api_key_here":
        pytest.skip("Setze GEMINI_API_KEY in .env, um den Live-Test auszuführen.")
    image = Image.new("RGB", (900, 600), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 50), "REWE\nLebensmitteleinkauf\nSUMME 2,00", fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    _, result = extract_receipt(buffer.getvalue(), settings)
    assert set(result) == {"recipient_raw", "date", "total_cost", "suggested_service"}
    assert result["total_cost"] == 2
