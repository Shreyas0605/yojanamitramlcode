"""
Deterministic optical mark recognition (OMR) for YojanaMitra answer sheets.

Why not let an AI "look" at the bubbles?  In live testing a vision model missed a
double-marked question in two independent reads. Bubble marks are a measurement problem,
so they are measured:

  * The server renders every sheet page itself (A4 at 150 dpi) with four solid corner
    markers and a binary code bar (sheet code + page number + checksum). The exact pixel
    position of every bubble and write-in box is stored with the sheet.
  * A photo is aligned by finding the four markers and applying a perspective transform;
    all four orientations are tried and the checksum must validate, so a rotated or
    upside-down photo still maps correctly and a different sheet can never be mistaken
    for this one.
  * Each bubble's ink coverage is measured. A bubble counts as marked only if it is clearly
    filled; faint/partial marks are "unclear", two filled bubbles are "multiple". Nothing in
    between is guessed.
  * Handwritten boxes are cropped precisely and only those crops are transcribed by the
    vision model (twice, with different instructions; both must agree).
"""
from __future__ import annotations

import io
import textwrap
from typing import Optional

import numpy as np

PAGE_W, PAGE_H = 1240, 1754          # A4 @ 150 dpi
MARK = 56                            # corner marker side (px)
MARGIN = 40
BUBBLE_R = 15
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # 32 symbols, no 0/O/1/I
CELL, GAP = 16, 4
CODE_BITS = 30 + 4 + 12              # 6 symbols x 5 bits, page (4 bits), CRC-12 (12 bits)
CONTENT_TOP_FIRST, CONTENT_TOP = 315, 160
CONTENT_BOTTOM = PAGE_H - MARGIN - MARK - 40
TEXT_X, OPT_X = 76, 114

FILLED, EMPTY = 0.42, 0.16           # ink-coverage thresholds for a bubble's inner disk


def marker_boxes():
    return [(MARGIN, MARGIN), (PAGE_W - MARGIN - MARK, MARGIN),
            (MARGIN, PAGE_H - MARGIN - MARK), (PAGE_W - MARGIN - MARK, PAGE_H - MARGIN - MARK)]


def marker_centers():
    return [(x + MARK / 2.0, y + MARK / 2.0) for x, y in marker_boxes()]


def _code_cells():
    total = CODE_BITS + 2   # + start/end guard cells (always black)
    width = total * (CELL + GAP) - GAP
    x0 = (PAGE_W - width) // 2
    y0 = MARGIN + (MARK - CELL) // 2
    return [(x0 + i * (CELL + GAP), y0) for i in range(total)]


# --------------------------------------------------------------------------- code bar
def _crc12(bits: list) -> int:
    """CRC-12 (polynomial 0x80F): detects every single-bit error and all bursts up to 12 bits."""
    reg = 0
    for b in bits:
        top = ((reg >> 11) & 1) ^ b
        reg = ((reg << 1) & 0xFFF) ^ (0x80F if top else 0)
    return reg


def encode_bits(code: str, page: int) -> list:
    sym = code.split("-")[-1]
    if len(sym) != 6 or any(c not in CODE_ALPHABET for c in sym) or not 0 <= page < 16:
        raise ValueError("bad sheet code/page")
    bits = []
    for c in sym:
        v = CODE_ALPHABET.index(c)
        bits += [(v >> k) & 1 for k in range(4, -1, -1)]
    bits += [(page >> k) & 1 for k in range(3, -1, -1)]
    crc = _crc12(bits)
    return bits + [(crc >> k) & 1 for k in range(11, -1, -1)]


def decode_bits(bits: list) -> Optional[tuple]:
    if len(bits) != CODE_BITS:
        return None
    data, crc = bits[:34], int("".join(map(str, bits[34:])), 2)
    if crc != _crc12(data):
        return None
    vals = [int("".join(map(str, data[i * 5:(i + 1) * 5])), 2) for i in range(6)]
    page = int("".join(map(str, data[30:34])), 2)
    return "YMS-" + "".join(CODE_ALPHABET[v] for v in vals), page


# --------------------------------------------------------------------------- fonts & layout
def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        for path in (name, "C:/Windows/Fonts/" + name, "/usr/share/fonts/truetype/dejavu/" + name):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _wrap(text: str, font, width: int) -> list:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(trial) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def layout(items: list) -> int:
    """Assign page + bubble/box coordinates to every item (in place). Returns the page count."""
    qfont, ofont, nfont = _font(22, True), _font(20), _font(17)
    page, y = 0, CONTENT_TOP_FIRST
    for it in items:
        lines = _wrap(f"{it['no']}.  " + it["text"], qfont, PAGE_W - TEXT_X - 90)
        notes = []
        if it.get("note"):
            notes += _wrap(it["note"], nfont, PAGE_W - OPT_X - 90)
        if it.get("show_if"):
            notes.append(f"Answer only if you marked '{' or '.join(it['show_if']['letters'])}' in Q{it['show_if']['no']}.")
        if it["input"] == "multi":
            notes.append("Tick ALL that apply.")
        # option rows
        rows, x, row = [], OPT_X, []
        for o in it.get("options") or []:
            w = 2 * BUBBLE_R + 10 + ofont.getlength(f"{o['letter']}. {o['label']}") + 34
            if row and x + w > PAGE_W - 80:
                rows.append(row)
                row, x = [], OPT_X
            row.append((o, x))
            x += w
        if row:
            rows.append(row)
        h = len(lines) * 30 + len(notes) * 24 + 10 + (len(rows) * 48 if rows else 76) + 18
        if y + h > CONTENT_BOTTOM:
            page, y = page + 1, CONTENT_TOP
        it["page"] = page
        it["_lines"], it["_notes"] = lines, notes
        it["text_y"] = y
        yy = y + len(lines) * 30 + len(notes) * 24 + 10
        if rows:
            it["bubbles"] = {}
            for r in rows:
                for o, ox in r:
                    it["bubbles"][o["letter"]] = [int(ox + BUBBLE_R), int(yy + BUBBLE_R + 4)]
                yy += 48
        else:
            it["box"] = [OPT_X, yy + 4, OPT_X + 560, yy + 62]
            yy += 76
        y = yy + 18
    return page + 1


def _draw_centered(d, text: str, y: int, font, fill):
    w = font.getlength(text)
    d.text(((PAGE_W - w) / 2.0, y), text, font=font, fill=fill)


def draw_page(items: list, page: int, pages: int, code: str, applicant: str, date_text: str,
              member_id: Optional[str] = None):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (PAGE_W, PAGE_H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    # Subtle brand watermark in the center (kept ultra-light so grayscale ink detection is unaffected)
    wm_size = 520
    wm_x0 = (PAGE_W - wm_size) // 2
    wm_y0 = 760
    d.rounded_rectangle([wm_x0, wm_y0, wm_x0 + wm_size, wm_y0 + wm_size], radius=110, fill=(255, 246, 238))
    wm_font = _font(230, True)
    wm_w = wm_font.getlength("YM")
    d.text(((PAGE_W - wm_w) / 2.0, wm_y0 + 135), "YM", font=wm_font, fill=(255, 255, 255))

    # Scanner alignment corner squares & binary code bar (must stay solid black)
    for x, y in marker_boxes():
        d.rectangle([x, y, x + MARK - 1, y + MARK - 1], fill=(0, 0, 0))
    for (x, y), bit in zip(_code_cells(), [1] + encode_bits(code, page) + [1]):
        if bit:
            d.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=(0, 0, 0))

    # Centered YojanaMitra header matching the reference answer sheet
    if page == 0:
        bx0 = (PAGE_W - 64) // 2
        by0 = 104
        d.rounded_rectangle([bx0, by0, bx0 + 64, by0 + 64], radius=14, fill=(249, 115, 22))
        bfont = _font(26, True)
        bw = bfont.getlength("YM")
        d.text(((PAGE_W - bw) / 2.0, by0 + 18), "YM", font=bfont, fill=(255, 255, 255))
        _draw_centered(d, "YojanaMitra", 178, _font(38, True), (17, 24, 39))
        _draw_centered(d, "Questionnaire Answer Sheet", 224, _font(22, True), (17, 24, 39))
        meta = f"{code}  ·  Page {page + 1} of {pages}" + (f"  ·  {applicant[:22]}" if applicant else "")
        if member_id:
            meta += f"  ·  Applicant ID: {member_id}"
        _draw_centered(d, meta, 256, _font(14), (100, 116, 139))
        d.line([(TEXT_X, 286), (PAGE_W - TEXT_X, 286)], fill=(30, 41, 59), width=2)
    else:
        _draw_centered(d, "YojanaMitra  ·  Questionnaire Answer Sheet",
                       94, _font(20, True), (17, 24, 39))
        page_meta = f"{code} · Page {page + 1} of {pages}" + (f" · Applicant ID: {member_id}" if member_id else "")
        _draw_centered(d, page_meta, 120, _font(14), (100, 116, 139))
        d.line([(TEXT_X, 140), (PAGE_W - TEXT_X, 140)], fill=(30, 41, 59), width=2)

    qfont, ofont, nfont = _font(22, True), _font(20), _font(17)
    for it in items:
        if it.get("page") != page:
            continue
        y = it["text_y"]
        for line in it["_lines"]:
            d.text((TEXT_X, y), line, font=qfont, fill=(17, 24, 39))
            y += 30
        for line in it["_notes"]:
            d.text((OPT_X, y), line, font=nfont, fill=(71, 85, 105))
            y += 24
        if it.get("bubbles"):
            labels = {o["letter"]: o["label"] for o in it["options"]}
            for letter, (cx, cy) in it["bubbles"].items():
                d.ellipse([cx - BUBBLE_R, cy - BUBBLE_R, cx + BUBBLE_R, cy + BUBBLE_R], outline=(30, 41, 59), width=2)
                d.text((cx + BUBBLE_R + 10, cy - 12), f"{letter}. {labels[letter]}", font=ofont, fill=(17, 24, 39))
        elif it.get("box"):
            x0, y0, x1, y1 = it["box"]
            d.rectangle([x0, y0, x1, y1], outline=(30, 41, 59), width=2)
            hint = {"number": "number" + (f" ({it['unit']})" if it.get("unit") else ""), "date": "date: DD / MM / YYYY"}.get(
                it.get("write_type"), "write your answer")
            d.text((x1 + 14, y0 + 18), hint, font=nfont, fill=(100, 116, 139))

    # Bottom divider & scanner instructions safely between bottom corner markers
    div_y = PAGE_H - MARGIN - MARK - 22
    d.line([(TEXT_X, div_y), (PAGE_W - TEXT_X, div_y)], fill=(30, 41, 59), width=2)
    _draw_centered(d, f"{code}  ·  Page {page + 1}/{pages}  ·  Fill circles completely with a dark pen  ·  Keep all 4 corner squares visible",
                   PAGE_H - MARGIN - MARK // 2 - 9, _font(14), (100, 116, 139))
    return img


def page_png(items, page, pages, code, applicant, date_text, member_id: Optional[str] = None) -> bytes:
    buf = io.BytesIO()
    draw_page(items, page, pages, code, applicant, date_text, member_id=member_id).save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# --------------------------------------------------------------------------- reading
class AlignmentError(ValueError):
    pass


def _to_gray(data: bytes):
    import cv2
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise AlignmentError("The file is not a readable image. Please upload a JPG or PNG photo.")
    h, w = img.shape
    s = 2600.0 / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img


def _marker_candidates(gray):
    import cv2
    h, w = gray.shape
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # RETR_LIST: on a photo the page sits inside a dark background region, which makes the
    # markers *inner* contours — they must not be filtered out as children.
    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    area_img = float(h * w)
    cands = []
    for c in contours:
        a = cv2.contourArea(c)
        if a < area_img * 0.00025 or a > area_img * 0.02:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        if not 0.6 <= bw / float(bh) <= 1.6:
            continue
        hull = cv2.convexHull(c)
        solidity = a / max(cv2.contourArea(hull), 1)
        fill = cv2.mean(binary[y:y + bh, x:x + bw])[0] / 255.0
        # solid squares fill ~100% of their box; a filled circle only ~78% — never a marker
        if solidity < 0.9 or fill < 0.88:
            continue
        m = cv2.moments(c)
        cands.append((m["m10"] / m["m00"], m["m01"] / m["m00"], a))
    return cands


def _pick_corners(cands, w, h):
    corners = [(0, 0), (w, 0), (0, h), (w, h)]
    picked = []
    for cx, cy in corners:
        best = None
        for c in cands:
            if (c[0] < w / 2) != (cx == 0) or (c[1] < h / 2) != (cy == 0):
                continue
            dist = (c[0] - cx) ** 2 + (c[1] - cy) ** 2
            if best is None or dist < best[0]:
                best = (dist, c)
        if best is None:
            return None
        picked.append(best[1])
    areas = [p[2] for p in picked]
    if max(areas) > 3.0 * min(areas):      # the four markers are printed the same size
        return None
    return [p[:2] for p in picked]


def _dark_mask(warped):
    import cv2
    blur = cv2.GaussianBlur(warped, (3, 3), 0)
    _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return binary > 0


def _read_bits(dark):
    bits = []
    for x, y in _code_cells():
        cell = dark[y + 3:y + CELL - 3, x + 3:x + CELL - 3]
        bits.append(1 if cell.mean() > 0.5 else 0)
    if bits[0] != 1 or bits[-1] != 1:
        return None
    return decode_bits(bits[1:-1])


def align(data: bytes):
    """Return (warped_gray_page, dark_mask, code, page). Raises AlignmentError."""
    import cv2
    gray = _to_gray(data)
    h, w = gray.shape
    picked = _pick_corners(_marker_candidates(gray), w, h)
    if picked is None:
        raise AlignmentError("We couldn't find the four black corner squares. Please retake the photo with the whole "
                             "page visible, flat, and in good light.")
    dst = np.float32(marker_centers())
    # try the four orientations; the checksum decides which one is right
    order_by_rot = [[0, 1, 2, 3], [2, 0, 3, 1], [3, 2, 1, 0], [1, 3, 0, 2]]
    for order in order_by_rot:
        src = np.float32([picked[i] for i in order])
        M = cv2.getPerspectiveTransform(src, dst)
        warped = cv2.warpPerspective(gray, M, (PAGE_W, PAGE_H), flags=cv2.INTER_LINEAR, borderValue=255)
        dark = _dark_mask(warped)
        decoded = _read_bits(dark)
        if decoded:
            return warped, dark, decoded[0], decoded[1]
    raise AlignmentError("This page's code could not be read. Please upload a clear photo of a sheet printed from "
                         "your YojanaMitra dashboard.")


def bubble_fill(dark, cx: int, cy: int, r: int = BUBBLE_R - 5) -> float:
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    disk = xx * xx + yy * yy <= r * r
    patch = dark[cy - r:cy + r + 1, cx - r:cx + r + 1]
    if patch.shape != disk.shape:
        return 0.0
    return float(patch[disk].mean())


def read_marks(items: list, dark, page: int) -> dict:
    """Measure bubbles for the items on `page`. Returns {no: {"status", "letters", "fills", "box_ink"}}."""
    out = {}
    for it in items:
        if it.get("page") != page:
            continue
        if it.get("bubbles"):
            fills = {L: round(bubble_fill(dark, x, y), 3) for L, (x, y) in it["bubbles"].items()}
            marked = [L for L, f in fills.items() if f >= FILLED]
            faint = [L for L, f in fills.items() if EMPTY < f < FILLED]
            if faint:
                status = "unclear"
            elif not marked:
                status = "blank"
            elif len(marked) > 1 and it["input"] != "multi":
                status = "multiple"
            else:
                status = "answered"
            out[it["no"]] = {"status": status, "letters": marked, "fills": fills}
        elif it.get("box"):
            x0, y0, x1, y1 = it["box"]
            inner = dark[y0 + 7:y1 - 6, x0 + 7:x1 - 6]
            ink = float(inner.mean()) if inner.size else 0.0
            out[it["no"]] = {"status": "blank" if ink < 0.004 else "written", "letters": [], "box_ink": round(ink, 4)}
    return out


def crop_box(warped, box) -> bytes:
    import cv2
    x0, y0, x1, y1 = box
    crop = warped[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4]
    ok, buf = cv2.imencode(".png", crop)
    return buf.tobytes()
