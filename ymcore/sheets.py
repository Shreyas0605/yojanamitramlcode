"""
Printable answer sheets (offline questionnaire) and reliable scanning of filled sheets.

Generation
    `create_sheet(user, scope)` freezes the current unified questionnaire into a sheet with a
    unique code, numbered questions and lettered answer bubbles. The server renders the pages
    (ymcore.omr) and stores the exact position of every bubble and write-in box.

Scanning (accuracy first)
    1. the photo is aligned using the four corner markers and the page's binary code bar is
       decoded (checksummed) — the sheet must belong to the uploading user;
    2. every bubble's ink coverage is MEASURED (deterministic OMR, not AI guesswork);
    3. handwritten boxes are cropped and transcribed twice; both transcriptions must agree
       and pass the attribute's validation;
    4. blank, faint, double-marked, illegible or inconsistent answers, and answers to questions
       that don't apply, are reported back for the user to confirm — never saved silently;
    5. accepted answers are stored through the attribute repository (source "document",
       verification "scanned_sheet", with the sheet code, page and question number as context).
"""
from __future__ import annotations

import io
import json
import logging
import secrets
from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import attributes as A
from . import llm, pipeline, questionnaire, store
from .attributes import REGISTRY, InvalidValue, normalize
from .logic import compare
from .models import M

log = logging.getLogger("ymcore.sheets")

LETTERS = "ABCDEFGHIJ"
MAX_BUBBLES = 10
# No fixed question cap: the print sheet must contain the complete current questionnaire.
MAX_QUESTIONS = None


class SheetError(ValueError):
    pass


def member_id(user) -> str:
    """Stable, printable public ID derived from the existing database user primary key."""
    return f"YM-{int(user.id):06d}"


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #
def _new_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O/1/I confusion when read back
    for _ in range(20):
        code = "YMS-" + "".join(secrets.choice(alphabet) for _ in range(6))
        if M.QuestionnaireSheet.query.get(code) is None:
            return code
    raise SheetError("could not allocate a sheet code")


def _item_for(no: int, q: dict) -> dict:
    attr = REGISTRY.get(q["attribute"])
    item = {"no": no, "attribute": attr.id, "text": q["text"], "kind": q.get("kind", "ask"),
            "note": q.get("note") or "", "unit": attr.unit, "options": [], "input": "write",
            "write_type": "text", "scheme_count": q.get("scheme_count", 0)}
    if q.get("kind") == "confirm" and q.get("current_display"):
        item["text"] = attr.question
        item["note"] = f"Currently recorded: {q['current_display']}. Mark the correct answer."
    if attr.type == A.BOOL:
        item["input"] = "yesno"
        item["options"] = [{"letter": "A", "value": True, "label": "Yes"},
                           {"letter": "B", "value": False, "label": "No"},
                           {"letter": "C", "value": None, "label": "Not sure"}]
    elif attr.type in (A.ENUM, A.MULTI) and attr.options and len(attr.options) <= MAX_BUBBLES - 1:
        item["input"] = "choice" if attr.type == A.ENUM else "multi"
        item["options"] = [{"letter": LETTERS[i], "value": o.value, "label": o.label} for i, o in enumerate(attr.options)]
        if attr.type == A.ENUM:
            item["options"].append({"letter": LETTERS[len(attr.options)], "value": None, "label": "Not sure"})
    elif attr.type in (A.INT, A.FLOAT):
        item["write_type"] = "number"
    elif attr.type == A.DATE:
        item["write_type"] = "date"
    elif attr.type == A.ENUM:
        item["write_type"] = "choice_text"      # too many options for bubbles: written answer
    return item


def create_sheet(user, *, scope: str = "matches", scheme_id: Optional[int] = None) -> dict:
    if scope == "scheme" and scheme_id:
        d = pipeline.scheme_detail(user, int(scheme_id), analyse=False, question_limit=None)
        if d is None:
            raise SheetError("scheme not found")
        qs = d["questionnaire"]["questions"]
        scope_key = f"scheme:{int(scheme_id)}"
    else:
        # Use the same extraction/inference path as the live matches screen so the frozen
        # paper sheet reflects the questions the app currently presents.
        res = pipeline.run_matches(user, sync_budget_s=0, allow_llm=True, question_limit=None)
        qs = res["questionnaire"]["questions"]
        scope_key = "matches"
    if not qs:
        raise SheetError("There are no open questions right now — nothing to print.")
    items = [_item_for(i + 1, q) for i, q in enumerate(qs)]
    by_attr = {it["attribute"]: it for it in items}
    for it, q in zip(items, qs):
        sif = q.get("show_if")
        if sif and sif["attribute"] in by_attr:
            parent = by_attr[sif["attribute"]]
            pattr = REGISTRY.get(parent["attribute"])
            letters = [o["letter"] for o in parent["options"] if o["value"] is not None
                       and compare(pattr, o["value"], sif.get("op", "eq"), sif.get("value")) is True]
            if letters:
                it["show_if"] = {"no": parent["no"], "letters": letters}
    from . import omr
    omr.layout(items)                      # exact page + bubble/box coordinates, stored with the sheet
    code = _new_code()
    row = M.QuestionnaireSheet(code=code, user_id=user.id, scope=scope_key, items_json=json.dumps(items))
    M.db.session.add(row)
    M.db.session.commit()
    return sheet_payload(row, user)


def sheet_payload(row, user) -> dict:
    items = json.loads(row.items_json)
    public = [{k: v for k, v in it.items() if not k.startswith("_")} for it in items]
    return {"code": row.code, "scope": row.scope, "created_at": row.created_at.isoformat() + "Z",
            "user_id": int(user.id), "member_id": member_id(user),
            "applicant": user.name, "items": public, "pages": max((it.get("page", 0) for it in items), default=0) + 1,
            "scans": json.loads(row.scans_json or "[]")}


def page_image(row, user, page: int) -> bytes:
    from . import omr
    items = json.loads(row.items_json)
    pages = max((it.get("page", 0) for it in items), default=0) + 1
    if not 0 <= page < pages:
        raise SheetError("no such page")
    # The current binary page marker allocates four bits to the page number.
    # Refuse unsupported pages as a normal sheet error instead of allowing
    # omr.encode_bits() to raise ValueError and turn the image route into 500.
    if page >= 16:
        raise SheetError("OMR page number exceeds the 16-page marker limit; export the questionnaire as JSON")
    return omr.page_png(items, page, pages, row.code, user.name or "", row.created_at.strftime("%d %b %Y"),
                        member_id=member_id(user))


def is_pdf(data: bytes) -> bool:
    """Return True when raw bytes look like a PDF document."""
    return bool(data) and b"%PDF-" in data[:1024]


def pdf_pages_to_images(data: bytes, *, dpi: int = 200, max_pages: int = 20, max_px: int = 2200, fmt: str = "png") -> list[bytes]:
    """Render pages of a PDF into bounded-size image byte buffers."""
    if not data:
        raise SheetError("The PDF file is empty.")
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        try:
            if doc.page_count == 0:
                raise SheetError("The PDF file has no pages.")
            pages = []
            for page in doc[:max_pages]:
                rect = page.rect
                long_side = max(rect.width, rect.height, 1.0)
                zoom = min(dpi / 72.0, max_px / long_side)
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                try:
                    if fmt == "jpeg":
                        pages.append(pix.tobytes("jpeg", jpg_quality=85))
                    else:
                        pages.append(pix.tobytes("png"))
                finally:
                    del pix
            return pages
        finally:
            doc.close()
            try:
                fitz.TOOLS.store_shrink(100)
            except Exception:
                pass
            import gc
            gc.collect()
    except ImportError:
        pass
    except SheetError:
        raise
    except Exception as e:
        raise SheetError(f"The PDF file could not be read ({e}).")

    try:
        import pypdfium2
        pdf = pypdfium2.PdfDocument(data)
        try:
            if len(pdf) == 0:
                raise SheetError("The PDF file has no pages.")
            pages = []
            for i in range(min(len(pdf), max_pages)):
                page = pdf[i]
                w, h = page.get_size()
                scale = min(dpi / 72.0, max_px / max(w, h, 1.0))
                bitmap = page.render(scale=scale)
                pil_img = bitmap.to_pil().convert("RGB")
                buf = io.BytesIO()
                pil_img.save(buf, format="JPEG" if fmt == "jpeg" else "PNG", quality=85)
                pages.append(buf.getvalue())
            return pages
        finally:
            pdf.close()
    except ImportError:
        raise SheetError("PDF uploads require PyMuPDF or pypdfium2 to be installed.")
    except SheetError:
        raise
    except Exception as e:
        raise SheetError(f"The PDF file could not be read ({e}).")


def expand_upload_pages(data: bytes, *, dpi: int = 200, max_pages: int = 20) -> list[bytes]:
    """Return a list of single-page image byte buffers for either an image or a PDF."""
    if is_pdf(data):
        return pdf_pages_to_images(data, dpi=dpi, max_pages=max_pages, max_px=2200, fmt="png")
    return [data]


def prepare_image(data: bytes) -> tuple:
    """Auto-rotate, normalise and downscale an uploaded photo for the vision model. Returns (jpeg, mime)."""
    from PIL import Image, ImageOps
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    except Exception as e:
        raise SheetError(f"The file is not a readable image ({e}).")
    img = img.convert("RGB")
    w, h = img.size
    s = min(1.0, 2000.0 / max(w, h))
    if s < 1.0:
        img = img.resize((int(w * s), int(h * s)))
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=90)
    return out.getvalue(), "image/jpeg"


def prepare_images(data: bytes, *, max_pages: int = 10, dpi: int = 120, max_px: int = 1200) -> list[tuple[bytes, str]]:
    """Normalise an uploaded image or PDF (up to max_pages) into [(jpeg, mime), ...] for vision models."""
    if is_pdf(data):
        pages = pdf_pages_to_images(data, dpi=dpi, max_pages=max_pages, max_px=max_px, fmt="jpeg")
        return [(p, "image/jpeg") for p in pages]
    return [prepare_image(data)]


def get_sheet(user, code: str):
    row = M.QuestionnaireSheet.query.get((code or "").strip().upper())
    if row is None or row.user_id != user.id:
        return None
    return row


# --------------------------------------------------------------------------- #
# Vision schemas
# --------------------------------------------------------------------------- #
class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Mark(_Base):
    """One question's reading (bubbles measured by OMR; write-ins transcribed)."""
    no: int
    status: Literal["answered", "blank", "unclear", "multiple"] = "blank"
    letters: List[str] = []
    written: Optional[str] = None


class SheetRead(_Base):
    sheet_code: Optional[str] = None
    answers: List[Mark]


class Transcript(_Base):
    no: int
    legible: bool = False
    text: Optional[str] = None

    @field_validator("text", mode="before")
    @classmethod
    def _t(cls, v):
        if v is None:
            return None
        s = str(v).strip()
        return s or None


class Transcripts(_Base):
    answers: List[Transcript]


VISION_SYSTEM = ("You read handwriting on scanned forms with great care. You report exactly what is written, never "
                 "what seems likely. You answer with a single JSON object only.")


def transcribe(crops: list) -> dict:
    """
    crops: [(item, png_bytes)]. Two independent transcriptions with different instructions;
    returns {no: text} only where both agree after normalisation (else the answer is unclear).
    """
    if not crops or not llm.available():
        return {}
    listing = "\n".join(f"Image {i + 1}: answer box of Q{it['no']} — expected: "
                        f"{'a number' + (' (' + it['unit'] + ')' if it.get('unit') else '') if it.get('write_type') == 'number' else 'a date' if it.get('write_type') == 'date' else 'a short text answer'}"
                        for i, (it, _) in enumerate(crops))
    prompts = [
        "Each attached image is one handwritten answer box from a form, in this order:\n" + listing +
        "\nCopy exactly what is handwritten in each box (digits and separators exactly as written). If any character "
        "is unreadable, set legible to false. Return JSON: {\"answers\": [{\"no\": <question number>, \"legible\": true, "
        "\"text\": \"...\"}]}",
        "Transcribe the handwriting in each answer box below, one box per image, character by character. Do not "
        "correct or complete anything; if you are not certain of every character, mark it illegible.\n" + listing +
        "\nReturn JSON: {\"answers\": [{\"no\": <question number>, \"legible\": true|false, \"text\": \"...\"}]}",
    ]
    images = [(png, "image/png") for _, png in crops]
    reads = []
    for p in prompts:
        res = llm.generate_json(system=VISION_SYSTEM, prompt=p, schema=Transcripts, purpose="sheet_handwriting",
                                images=images, max_tokens=1500, timeout=120)
        reads.append({t.no: t for t in res.data.answers})
    out = {}
    for it, _ in crops:
        a, b = reads[0].get(it["no"]), reads[1].get(it["no"])
        if not (a and b and a.legible and b.legible and a.text and b.text):
            continue
        attr = REGISTRY.get(it["attribute"])
        try:
            va, vb = normalize(attr, a.text), normalize(attr, b.text)
        except InvalidValue:
            continue
        if va is not None and _agree(va, vb):
            out[it["no"]] = a.text
    return out

# --------------------------------------------------------------------------- #
# Mapping a read to attribute values
# --------------------------------------------------------------------------- #
def _interpret(item: dict, mark: Optional[Mark]):
    """Return ("value", v) | ("blank", None) | ("not_sure", None) | ("ambiguous", reason)."""
    if mark is None or mark.status == "blank":
        return "blank", None
    if mark.status in ("unclear", "multiple") and item["input"] != "multi":
        return "ambiguous", "the mark is unclear" if mark.status == "unclear" else "more than one bubble is marked"
    attr = REGISTRY.get(item["attribute"])
    if item["input"] == "multi" and mark.status == "unclear":
        return "ambiguous", "some marks are faint or unclear"
    if item["options"]:
        by_letter = {o["letter"]: o for o in item["options"]}
        letters = [l for l in dict.fromkeys(mark.letters) if l]
        if not letters:
            return ("blank", None) if not mark.written else ("ambiguous", "a written note was found instead of a mark")
        if any(l not in by_letter for l in letters):
            return "ambiguous", "a mark outside the printed options was read"
        if item["input"] == "multi":
            if mark.status == "unclear":
                return "ambiguous", "the marks are unclear"
            vals = [by_letter[l]["value"] for l in letters if by_letter[l]["value"] is not None]
            return "value", vals
        if len(letters) != 1:
            return "ambiguous", "more than one bubble is marked"
        v = by_letter[letters[0]]["value"]
        return ("not_sure", None) if v is None else ("value", v)
    text = (mark.written or "").strip()
    if not text:
        return "blank", None
    try:
        v = normalize(attr, text)
    except InvalidValue as e:
        return "ambiguous", f"the written answer could not be understood ({e})"
    if v is None:
        return "blank", None
    return "value", v


def _agree(a, b) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return sorted(map(str, a)) == sorted(map(str, b))
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(float(a) - float(b)) < 1e-9
        except (TypeError, ValueError):
            return False
    return a == b


def interpret_reads(items: list, reads: list, *, items_all: Optional[list] = None, snap=None) -> dict:
    """
    Combine one or more reads of the questions in `items` into accepted values and items that
    need confirmation. `items_all` + `snap` let a dependent question be checked against a parent
    answer that is on another page (already stored in the user's profile).
    """
    accepted, ambiguous, blank, not_sure, not_applicable = {}, [], [], [], []
    marks_by_read = [{m.no: m for m in r.answers} for r in reads]
    results = {}
    for it in items:
        outs = [_interpret(it, mk.get(it["no"])) for mk in marks_by_read]
        kinds = {o[0] for o in outs}
        if len(kinds) == 1 and "value" in kinds:
            vals = [o[1] for o in outs]
            if all(_agree(vals[0], v) for v in vals[1:]):
                results[it["no"]] = ("value", vals[0])
            else:
                results[it["no"]] = ("ambiguous", "the two readings of your sheet disagreed")
        elif kinds == {"blank"}:
            results[it["no"]] = ("blank", None)
        elif kinds == {"not_sure"}:
            results[it["no"]] = ("not_sure", None)
        else:
            reason = next((o[1] for o in outs if o[0] == "ambiguous"), "the two readings of your sheet disagreed")
            results[it["no"]] = ("ambiguous", reason)
    # dependent questions: drop answers whose parent answer makes them not applicable
    by_no = {it["no"]: it for it in (items_all or items)}
    for it in items:
        sif = it.get("show_if")
        kind, val = results[it["no"]]
        if not sif or kind != "value" or sif["no"] not in by_no:
            continue
        parent = by_no[sif["no"]]
        pk, pv = results.get(sif["no"], ("blank", None))
        if pk == "ambiguous":
            results[it["no"]] = ("ambiguous", f"it depends on your answer to Q{sif['no']}, which needs confirming")
            continue
        if pk != "value" and snap is not None:      # parent on another page: use the stored answer
            pf = snap.get(parent["attribute"])
            if pf is not None and pf.usable and pf.kind == "explicit":
                pk, pv = "value", pf.value
        if pk == "value":
            ok_vals = [o["value"] for o in parent["options"] if o["letter"] in sif["letters"]]
            if not any(_agree(pv, x) for x in ok_vals):
                results[it["no"]] = ("not_applicable", None)
    for it in items:
        kind, val = results[it["no"]]
        entry = {"no": it["no"], "attribute": it["attribute"], "question": it["text"]}
        if kind == "value":
            accepted[it["attribute"]] = (it, val)
        elif kind == "ambiguous":
            ambiguous.append(dict(entry, reason=val))
        elif kind == "blank":
            blank.append(entry)
        elif kind == "not_sure":
            not_sure.append(entry)
        else:
            not_applicable.append(entry)
    return {"accepted": accepted, "ambiguous": ambiguous, "blank": blank, "not_sure": not_sure,
            "not_applicable": not_applicable}


# --------------------------------------------------------------------------- #
# Scan entry point
# --------------------------------------------------------------------------- #
def scan(user, data: bytes, *, code: Optional[str] = None) -> dict:
    """Read one photographed or PDF page of an answer sheet and save every clearly marked answer."""
    from . import omr
    if is_pdf(data):
        data = pdf_pages_to_images(data, dpi=200, max_pages=1)[0]
    try:
        warped, dark, read_code, page = omr.align(data)
    except omr.AlignmentError as e:
        raise SheetError(str(e))
    row = get_sheet(user, read_code)
    if row is None:
        raise SheetError(f"Sheet {read_code} was not printed from your account. Please upload a sheet printed from "
                         f"your own YojanaMitra dashboard.")
    if code and code.strip().upper() != read_code:
        raise SheetError(f"This photo is of sheet {read_code}, not {code.strip().upper()}.")
    items = json.loads(row.items_json)
    page_items = [it for it in items if it.get("page", 0) == page]
    raw = omr.read_marks(items, dark, page)

    crops = [(it, omr.crop_box(warped, it["box"])) for it in page_items
             if it.get("box") and raw.get(it["no"], {}).get("status") == "written"]
    try:
        texts = transcribe(crops)
    except llm.LLMUnavailable:
        texts = {}
    marks = []
    for it in page_items:
        r = raw.get(it["no"], {"status": "blank", "letters": []})
        if r["status"] == "written":
            t = texts.get(it["no"])
            marks.append(Mark(no=it["no"], status="answered", written=t) if t else
                         Mark(no=it["no"], status="unclear"))
        else:
            marks.append(Mark(no=it["no"], status=r["status"], letters=r["letters"]))
    # parents of dependent questions may be on another page: use the stored answer
    snap = store.snapshot(user, sync=False, with_inferences=False)
    out = interpret_reads(page_items, [SheetRead(sheet_code=read_code, answers=marks)], items_all=items, snap=snap)

    # an answer changed in the app AFTER this sheet was printed is never overwritten by the old sheet
    newer = {r.attr_id: r for r in M.UserAttribute.query.filter(
        M.UserAttribute.user_id == user.id, M.UserAttribute.attr_id.in_(list(out["accepted"]))).all()}
    for aid in list(out["accepted"]):
        r = newer.get(aid)
        it, val = out["accepted"][aid]
        if r is not None and r.updated_at and r.updated_at > row.created_at and json.loads(r.value_json) != val:
            del out["accepted"][aid]
            out["ambiguous"].append({"no": it["no"], "attribute": aid, "question": it["text"],
                                     "reason": "you changed this answer after the sheet was printed"})
    values = {aid: val for aid, (it, val) in out["accepted"].items()}
    saved = []
    if values:
        result = store.set_attributes(user, values, source="document", verification="scanned_sheet",
                                      context={"sheet": row.code, "page": page + 1,
                                               "questions": {aid: it["no"] for aid, (it, _) in out["accepted"].items()}})
        for aid, (it, val) in out["accepted"].items():
            saved.append({"no": it["no"], "attribute": aid, "question": it["text"],
                          "display": store.display_value(REGISTRY.get(aid), val),
                          "status": "saved" if aid in result["changed"] else "confirmed"})
    pages = max((it.get("page", 0) for it in items), default=0) + 1
    scan_record = {"at": datetime.utcnow().isoformat() + "Z", "page": page + 1, "saved": [s["no"] for s in saved],
                   "ambiguous": [a["no"] for a in out["ambiguous"]], "blank": [b["no"] for b in out["blank"]],
                   "fills": {str(k): v.get("fills") for k, v in raw.items() if v.get("fills")}}
    scans = json.loads(row.scans_json or "[]")
    scans.append(scan_record)
    row.scans_json = json.dumps(scans[-20:])
    M.db.session.commit()
    return {"sheet_code": row.code, "page": page + 1, "pages": pages, "saved": saved,
            "needs_confirmation": out["ambiguous"], "unanswered": out["blank"], "not_sure": out["not_sure"],
            "not_applicable": out["not_applicable"], "total_questions": len(page_items)}

# --------------------------------------------------------------------------- #
# Generic document classification (vault uploads) via the shared LLM layer
# --------------------------------------------------------------------------- #
class DocRead(_Base):
    doc_type: str = "Unknown"
    is_yojanamitra_answer_sheet: bool = False
    extracted_data: dict = {}
    confidence: float = 0.0

    @field_validator("extracted_data", mode="before")
    @classmethod
    def _ed(cls, v):
        return v if isinstance(v, dict) else {}

    @field_validator("confidence", mode="before")
    @classmethod
    def _conf(cls, v):
        try:
            return max(0.0, min(1.0, float(v)))
        except (TypeError, ValueError):
            return 0.0


def classify_document(data: bytes) -> dict:
    images = prepare_images(data, max_pages=10, dpi=150)
    prompt = ("Identify this document. If it is an Indian government document (Aadhaar card, ration card, income "
              "certificate, caste certificate, disability certificate, domicile certificate, bank passbook, marks card, "
              "etc.) set doc_type to its name and copy the key fields exactly as printed (e.g. Name, Date of Birth, "
              "Gender, Card Type, Category, Annual Income, Disability Percentage, Certificate Number). If it is a printed "
              "YojanaMitra answer sheet (numbered questions with answer bubbles and a code like YMS-XXXXXX), set "
              "doc_type to \"YojanaMitra Answer Sheet\" and is_yojanamitra_answer_sheet to true. Never guess values you "
              "cannot read. Return JSON: {\"doc_type\": str, \"is_yojanamitra_answer_sheet\": bool, "
              "\"extracted_data\": {field: value}, \"confidence\": 0.0-1.0}.")
    res = llm.generate_json(system=VISION_SYSTEM, prompt=prompt, schema=DocRead, purpose="document_classification",
                            images=images, max_tokens=1500, timeout=120)
    return res.data.model_dump()
