import io
import re
from datetime import datetime

import fitz  # PyMuPDF
import pytesseract
from PIL import Image


def _ocr_image_bytes(img_bytes: bytes) -> str:
    try:
        with Image.open(io.BytesIO(img_bytes)) as img:
            return pytesseract.image_to_string(img).strip()
    except Exception:
        return ""


def extract_text_from_bytes(data: bytes, mime_type: str) -> str:
    """Extract text deterministically from PDF (with OCR fallback for scanned PDFs), images, or text."""
    if mime_type == "application/pdf":
        text_parts: list[str] = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page in doc:
                page_text = page.get_text("text").strip()
                if not page_text:
                    pix = page.get_pixmap(dpi=200)
                    page_text = _ocr_image_bytes(pix.tobytes("png"))
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts).strip()
    if mime_type.startswith("image/"):
        return _ocr_image_bytes(data)
    if mime_type.startswith("text/"):
        return data.decode("utf-8", errors="replace").strip()
    return ""


def _parse_amount_minor(raw_amount: str) -> int | None:
    cleaned = raw_amount.replace(",", "").strip()
    try:
        val = float(cleaned)
        return int(round(val * 100))
    except ValueError:
        return None


def parse_invoice_text(text: str, filename: str = "") -> tuple[dict, dict]:
    """
    Deterministic regex/heuristic invoice parser.
    Returns (extracted_fields, confidence_scores) without inventing missing values.
    """
    fields: dict = {}
    scores: dict = {}

    if not text:
        return fields, scores

    # Currency detection
    if "₹" in text or re.search(r"\bINR\b", text, re.IGNORECASE):
        fields["currency"] = "INR"
        scores["currency"] = 0.95
    elif "€" in text or re.search(r"\bEUR\b", text, re.IGNORECASE):
        fields["currency"] = "EUR"
        scores["currency"] = 0.95
    elif "£" in text or re.search(r"\bGBP\b", text, re.IGNORECASE):
        fields["currency"] = "GBP"
        scores["currency"] = 0.95
    elif "$" in text or re.search(r"\bUSD\b", text, re.IGNORECASE):
        fields["currency"] = "USD"
        scores["currency"] = 0.90

    # Order ID
    order_match = re.search(
        r"(?:Order\s*(?:ID|No\.?|Number|#)\s*[:\-]?\s*)([A-Z0-9\-]{5,32})",
        text,
        re.IGNORECASE,
    )
    if order_match:
        fields["external_order_id"] = order_match.group(1).strip()
        scores["external_order_id"] = 0.95

    # Invoice number
    inv_match = re.search(
        r"(?:Invoice\s*(?:No\.?|Number|#)\s*[:\-]?\s*)([A-Z0-9\-/]{4,32})",
        text,
        re.IGNORECASE,
    )
    if inv_match:
        fields["invoice_number"] = inv_match.group(1).strip()
        scores["invoice_number"] = 0.92

    # Merchant / Seller
    merchant_match = re.search(
        r"(?:Sold\s*By|Merchant|Seller|Vendor)\s*[:\-]?\s*([^\n\r]{2,80})",
        text,
        re.IGNORECASE,
    )
    if merchant_match:
        fields["merchant_name"] = merchant_match.group(1).strip(" .,-")
        scores["merchant_name"] = 0.88
    else:
        for known in ["Amazon", "Flipkart", "Apple", "Best Buy", "Walmart", "Target", "Croma"]:
            if re.search(rf"\b{known}\b", text, re.IGNORECASE):
                fields["merchant_name"] = known
                scores["merchant_name"] = 0.85
                break

    # Total paid amount
    total_match = re.search(
        r"(?:Grand\s*Total|Total\s*Paid|Order\s*Total|Invoice\s*Total|Total)\s*[:\-]?\s*(?:₹|\$|€|£|INR|USD|EUR|GBP)?\s*([0-9,]+\.[0-9]{2}|[0-9,]+)",
        text,
        re.IGNORECASE,
    )
    if total_match:
        minor = _parse_amount_minor(total_match.group(1))
        if minor is not None:
            fields["total_amount_minor"] = minor
            scores["total_amount_minor"] = 0.92

    # Date extraction (YYYY-MM-DD or DD/MM/YYYY or Month DD, YYYY)
    date_match = re.search(
        r"(?:Order\s*Date|Invoice\s*Date|Date)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})",
        text,
        re.IGNORECASE,
    )
    if date_match:
        raw_date = date_match.group(1)
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                parsed = datetime.strptime(raw_date, fmt)
                fields["order_date"] = parsed.date().isoformat()
                scores["order_date"] = 0.90
                break
            except ValueError:
                continue

    # Product line item heuristic
    item_match = re.search(
        r"(?:Item|Product|Description)\s*[:\-]\s*([^\n\r]{3,120})",
        text,
        re.IGNORECASE,
    )
    if item_match:
        fields["product_name"] = item_match.group(1).strip()
        scores["product_name"] = 0.82
    elif filename:
        clean_name = re.sub(r"\.[a-zA-Z0-9]+$", "", filename).replace("_", " ").replace("-", " ")
        if clean_name:
            fields["product_name"] = clean_name[:120]
            scores["product_name"] = 0.45

    return fields, scores
