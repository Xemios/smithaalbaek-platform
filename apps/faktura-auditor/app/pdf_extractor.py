from __future__ import annotations

import io
from pathlib import PurePosixPath
from typing import Any

from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_EXTRACTED_XML_BYTES = 512 * 1024  # 512 KB cap on decompressed XML payload

FACTURX_XML_FILENAMES: tuple[str, ...] = (
    "factur-x.xml",
    "zugferd-invoice.xml",
    "xrechnung.xml",
)


class PdfExtractionError(ValueError):
    """Error raised when a PDF cannot be read or contains no supported Factur-X XML."""


def _normalize_attachment_name(name: str) -> str:
    # Handle Windows or POSIX path prefixes inside embedded file names cleanly.
    cleaned = name.replace("\\", "/")
    return PurePosixPath(cleaned).name.lower()


def _iter_af_attachments(reader: PdfReader) -> list[tuple[str, bytes]]:
    """Fallback extractor for PDF/A-3 /AF (Associated Files) arrays if not in /Names/EmbeddedFiles."""
    results: list[tuple[str, bytes]] = []
    root = reader.trailer.get("/Root")
    if root is None:
        return results
    root_obj: Any = root.get_object() if hasattr(root, "get_object") else root
    af_array = root_obj.get("/AF")
    if af_array is None:
        return results
    af_obj: Any = af_array.get_object() if hasattr(af_array, "get_object") else af_array
    if not isinstance(af_obj, list):
        return results

    for entry in af_obj:
        spec = entry.get_object() if hasattr(entry, "get_object") else entry
        if not isinstance(spec, dict):
            continue
        raw_name = spec.get("/UF") or spec.get("/F")
        ef = spec.get("/EF")
        if not raw_name or not ef:
            continue
        ef_obj = ef.get_object() if hasattr(ef, "get_object") else ef
        stream_ref = ef_obj.get("/UF") or ef_obj.get("/F")
        if stream_ref is None:
            continue
        stream_obj = stream_ref.get_object() if hasattr(stream_ref, "get_object") else stream_ref
        if hasattr(stream_obj, "get_data"):
            data = stream_obj.get_data()
            if isinstance(data, bytes):
                results.append((str(raw_name), data))
    return results


def extract_facturx_xml_from_pdf(
    pdf_bytes: bytes,
    *,
    max_xml_bytes: int = MAX_EXTRACTED_XML_BYTES,
) -> tuple[str, str]:
    """Extract embedded Factur-X / ZUGFeRD / XRechnung XML from a hybrid PDF/A-3 strictly in memory.

    Returns ``(xml_text, matched_filename)`` or raises :class:`PdfExtractionError`.
    """
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise PdfExtractionError("Filen er ikke en gyldig PDF (mangler %PDF-header).")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes), strict=False)
    except (PdfReadError, Exception) as exc:
        raise PdfExtractionError(f"PDF-filen kunne ikke læses: {exc}") from exc

    if reader.is_encrypted:
        raise PdfExtractionError("Krypterede PDF-filer understøttes ikke — upload en ukrypteret Factur-X PDF/A-3.")

    candidates: dict[str, tuple[str, bytes]] = {}
    try:
        for att_name, payloads in reader.attachments.items():
            if not payloads:
                continue
            norm = _normalize_attachment_name(str(att_name))
            raw_payload = payloads[0]
            if isinstance(raw_payload, bytes):
                candidates[norm] = (str(att_name), raw_payload)
    except Exception as exc:
        raise PdfExtractionError(f"Kunne ikke læse indlejrede filer i PDF: {exc}") from exc

    if not any(target in candidates for target in FACTURX_XML_FILENAMES):
        try:
            af_attachments = _iter_af_attachments(reader)
        except (PdfReadError, KeyError, TypeError, ValueError):
            af_attachments = []
        for att_name, raw_payload in af_attachments:
            norm = _normalize_attachment_name(att_name)
            candidates.setdefault(norm, (att_name, raw_payload))

    for target in FACTURX_XML_FILENAMES:
        if target in candidates:
            original_name, xml_bytes = candidates[target]
            if len(xml_bytes) > max_xml_bytes:
                raise PdfExtractionError(
                    f"Den indlejrede XML-fil '{original_name}' overstiger grænsen på 512 KB."
                )
            try:
                xml_text = xml_bytes.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise PdfExtractionError(
                    f"Den indlejrede XML-fil '{original_name}' er ikke gyldig UTF-8."
                ) from exc
            return xml_text, original_name

    supported = ", ".join(FACTURX_XML_FILENAMES)
    raise PdfExtractionError(
        f"PDF-filen indeholder ingen indlejret Factur-X/ZUGFeRD/XRechnung XML ({supported})."
    )
