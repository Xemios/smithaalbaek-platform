from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from .catalog import get_catalog, get_customers
from .exporters import (
    build_bc_uniconta_order_draft,
    build_economic_order_draft,
    build_n8n_webhook_payload,
)
from .models import (
    CatalogItem,
    CustomerRecord,
    OrderSummary,
    ParsedCustomer,
    ParsedDelivery,
    ParsedOrderLine,
    ParseOrderRequest,
    ParseOrderResponse,
    QaFlag,
)

Q2 = Decimal("0.01")

DANISH_MONTHS = {
    "jan": 1, "januar": 1,
    "feb": 2, "februar": 2,
    "mar": 3, "marts": 3,
    "apr": 4, "april": 4,
    "maj": 5,
    "jun": 6, "juni": 6,
    "jul": 7, "juli": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "okt": 10, "oktober": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

DANISH_WEEKDAYS = {
    "mandag": 0,
    "tirsdag": 1,
    "onsdag": 2,
    "torsdag": 3,
    "fredag": 4,
    "lørdag": 5,
    "søndag": 6,
}

UNIT_NORMALIZATION = {
    "stk": "STK", "stk.": "STK", "styk": "STK", "stykker": "STK", "x": "STK",
    "rl": "RL", "rl.": "RL", "rulle": "RL", "ruller": "RL",
    "m": "M", "meter": "M",
    "æsk": "ÆSK", "æske": "ÆSK", "æsker": "ÆSK", "pk": "PK", "pakke": "PK", "pakker": "PK",
    "kasse": "KASSE", "kasser": "KASSE", "ks": "KASSE",
}

SIGNATURE_MARKERS = re.compile(
    r"^\s*(med\s+venlig\s+hilsen|venlig\s+hilsen|mvh\.?|bedste\s+hilsner|sendt\s+fra\s+min|---+|\s*__+)\b",
    re.IGNORECASE,
)

METADATA_LINE_RE = re.compile(
    r"^\s*(kundenr\.?|kunde|rekvisitionsnr\.?|rekvisition|po[\s-]?nr\.?|ønsket\s+levering|leveringsdato|leveringsadresse|leveres|adresse|tlf\.?|telefon|mobil|husk\s+venligst|ring\s+til|skal\s+leveres|hej|kære|hermed|vi\s+vil\s+gerne|vi\s+står|varer:?)\b",
    re.IGNORECASE,
)

VAGUE_PHRASES_RE = re.compile(
    r"\b(samme\s+som\s+sidst|dem\s+vi\s+fik\s+sidst|som\s+sidst|et\s+par|en\s+pose|lidt\s+ekstra|som\s+aftalt|sædvanlige)\b",
    re.IGNORECASE,
)

SKU_CODE_RE = re.compile(r"\b((?:VVS|EL|IND|SKU)-\d{4,8})\b", re.IGNORECASE)

PACK_QTY_RE = re.compile(
    r"(?P<packs>\d+)\s*(?:kasser|kasse|ks\.?|pakker|pakke|pk\.?|æsker|æske)\s*(?:à|a|á|x|med)\s*(?P<per_pack>\d+)\s*(?P<unit>stk\.?|ruller|rulle|rl\.?|m)?",
    re.IGNORECASE,
)

LEAD_QTY_RE = re.compile(
    r"^(?:[-•*]\s*)?(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|stykker|styk|ruller|rulle|rl\.?|æsker|æske|æsk\.?|pakker|pakke|pk\.?|kasser|kasse|ks\.?|meter|m|x)\b\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

PAREN_QTY_RE = re.compile(
    r"\(\s*(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|rl\.?|ruller|æsk\.?|pk\.?|kasser)?\s*\)",
    re.IGNORECASE,
)

TRAIL_QTY_RE = re.compile(
    r"\b(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|rl\.?|ruller|rulle|æsker|æske|æsk\.?|pk\.?|kasser|kasse)\b",
    re.IGNORECASE,
)


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Q2, rounding=ROUND_HALF_UP)


def _split_body_and_signature(body: str) -> tuple[str, str]:
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if SIGNATURE_MARKERS.search(line):
            return ("\n".join(lines[:idx]), "\n".join(lines[idx:]))
    return (body, "")


def _match_customer(
    sender_email: str,
    full_text: str,
    customers: list[CustomerRecord],
) -> CustomerRecord | None:
    email_lower = sender_email.strip().lower()
    if "@" in email_lower:
        domain = email_lower.split("@", 1)[1]
        for cust in customers:
            if cust.email_domain.lower() == domain:
                return cust

    cust_no_match = re.search(r"\b(K-\d{3,6})\b", full_text, re.IGNORECASE)
    if cust_no_match:
        code = cust_no_match.group(1).upper()
        for cust in customers:
            if cust.customer_number.upper() == code:
                return cust

    full_lower = full_text.lower()
    for cust in customers:
        short_name = cust.name.replace(" (Fiktiv)", "").lower()
        if short_name in full_lower:
            return cust
    return None


def _extract_contact_and_phone(signature_text: str, full_text: str) -> tuple[str | None, str | None]:
    phone_match = re.search(
        r"(?:tlf\.?|telefon|mobil|ring(?:\s+til\s+mig)?\s+på)[:\s]*((?:\+45\s*)?(?:\d{2}[\s-]?){4})",
        full_text,
        re.IGNORECASE,
    )
    phone = re.sub(r"\s+", " ", phone_match.group(1)).strip() if phone_match else None

    contact_name = None
    sig_lines = [ln.strip() for ln in signature_text.splitlines() if ln.strip()]
    for ln in sig_lines[1:4]:
        if re.search(r"(aps|a/s|i/s|tlf|telefon|sendt\s+fra|@|\d{4})", ln, re.IGNORECASE):
            continue
        if 2 <= len(ln.split()) <= 4 and all(part[0].isalpha() for part in ln.split()):
            contact_name = ln
            break
    return (contact_name, phone)


def _extract_po_reference(subject: str, body: str) -> str | None:
    combined = f"{subject}\n{body}"
    for pattern in (
        r"(?:rekvisitionsnr\.?|rekvisition|po[\s-]?nr\.?|indkøbsordre|ordre[\s-]?ref\.?|sagsnr\.?|ref\.?)[:\s#]*([A-ZÆØÅ0-9][A-ZÆØÅ0-9/_-]{2,24})",
        r"\b((?:PO|SAG|REK)-\d{4}-\d{2,6})\b",
    ):
        match = re.search(pattern, combined, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip(".,;:")
            if any(ch.isdigit() for ch in candidate):
                return candidate.upper()
    return None


def _extract_discount_mention(text: str) -> Decimal | None:
    match = re.search(
        r"(\d+(?:[.,]\d+)?)\s*%\s*(?:projekt\s*)?rabat",
        text,
        re.IGNORECASE,
    )
    if match:
        return Decimal(match.group(1).replace(",", "."))
    return None


def _extract_delivery(
    subject: str,
    main_body: str,
    ref_date: date,
    matched_customer: CustomerRecord | None,
) -> tuple[ParsedDelivery, list[QaFlag]]:
    combined = f"{subject}\n{main_body}"
    flags: list[QaFlag] = []

    is_rush = bool(
        re.search(r"\b(haster|hasteordre|hurtigst\s+muligt|asap|akut|straks)\b", combined, re.IGNORECASE)
    )
    is_pickup = bool(
        re.search(r"\b(afhentning|afhenter\s+selv|henter\s+selv)\b", combined, re.IGNORECASE)
    )
    delivery_method = "pickup" if is_pickup else "shipping"

    # Dansk gadeadresse + 4-cifret postnummer + by
    addr_match = re.search(
        r"([A-ZÆØÅ][a-zæøåA-ZÆØÅ.-]+(?:\s+[A-ZÆØÅa-zæøå.-]+){0,2}\s+\d{1,4}[A-Za-z]?(?:,\s*\d+\.?\s*(?:tv|th|mf))?,\s*\d{4}\s+[A-ZÆØÅ][a-zæøåA-ZÆØÅ-]+(?:\s+(?:[A-ZÆØÅ]{1,2}|[A-ZÆØÅ][a-zæøå]+))?)",
        main_body,
    )
    delivery_address: str | None = None
    if addr_match:
        delivery_address = re.sub(r"\s+", " ", addr_match.group(1)).strip(" .")
        delivery_address = re.sub(
            r"^(?:leveres\s+til|sendes\s+til|til\s+vores\s+lager\s+på|på\s+byggepladsen|på|til|ved|adresse:?)\s+",
            "",
            delivery_address,
            flags=re.IGNORECASE,
        )
    elif matched_customer and not is_pickup:
        delivery_address = matched_customer.default_address

    differs = False
    if delivery_address and matched_customer and not is_pickup:
        if delivery_address.lower() != matched_customer.default_address.lower():
            differs = True
            flags.append(
                QaFlag(
                    code="ALTERNATE_DELIVERY_ADDRESS",
                    severity="info",
                    title="Afvigende leveringsadresse (byggeplads/projektadresse)",
                    detail=(
                        f"Leveres til '{delivery_address}' i stedet for kundens stamadresse "
                        f"'{matched_customer.default_address}'. Kontroller fragtbrev."
                    ),
                )
            )
    elif not delivery_address and not is_pickup:
        flags.append(
            QaFlag(
                code="MISSING_DELIVERY_ADDRESS",
                severity="warning",
                title="Leveringsadresse mangler",
                detail="Ingen dansk leveringsadresse fundet i mailen, og kunden kunne ikke slås op i ERP.",
            )
        )

    # Leveringsdato-ekstraktion
    requested_date: date | None = None
    raw_phrase: str | None = None
    date_conf = "low"

    # 1. ISO-dato (2027-01-12)
    iso_m = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", combined)
    if iso_m:
        try:
            requested_date = date.fromisoformat(iso_m.group(1))
            raw_phrase = iso_m.group(1)
            date_conf = "high"
        except ValueError:
            pass

    # 2. Dansk tekst-dato (12. januar 2027 / 12. jan)
    if requested_date is None:
        dk_text_m = re.search(
            r"\b(\d{1,2})\.?\s+(januar|jan|februar|feb|marts|mar|april|apr|maj|juni|jun|juli|jul|august|aug|september|sept|sep|oktober|okt|november|nov|december|dec)(?:\s+(20\d{2}))?\b",
            combined,
            re.IGNORECASE,
        )
        if dk_text_m:
            day = int(dk_text_m.group(1))
            month = DANISH_MONTHS[dk_text_m.group(2).lower()]
            year = int(dk_text_m.group(3)) if dk_text_m.group(3) else ref_date.year
            try:
                cand = date(year, month, day)
                if not dk_text_m.group(3) and cand < ref_date:
                    cand = date(year + 1, month, day)
                requested_date = cand
                raw_phrase = dk_text_m.group(0)
                date_conf = "high"
            except ValueError:
                pass

    # 3. Dansk numerisk dato (d. 15/1 eller 15/01-2027)
    if requested_date is None:
        dk_num_m = re.search(
            r"(?:d\.?\s*|den\s+|leveringsdato[:\s]+)(\d{1,2})[/.](\d{1,2})(?:[/. -](20\d{2}))?\b",
            combined,
            re.IGNORECASE,
        )
        if dk_num_m:
            day, month = int(dk_num_m.group(1)), int(dk_num_m.group(2))
            year = int(dk_num_m.group(3)) if dk_num_m.group(3) else ref_date.year
            try:
                cand = date(year, month, day)
                if not dk_num_m.group(3) and cand < ref_date:
                    cand = date(year + 1, month, day)
                requested_date = cand
                raw_phrase = dk_num_m.group(0).strip()
                date_conf = "high"
            except ValueError:
                pass

    # 4. Ugenummer (fx "i uge 3")
    if requested_date is None:
        week_m = re.search(r"\buge\s+(\d{1,2})\b", combined, re.IGNORECASE)
        if week_m:
            week_num = int(week_m.group(1))
            if 1 <= week_num <= 53:
                iso_year = ref_date.isocalendar().year
                try:
                    cand = date.fromisocalendar(iso_year, week_num, 1)
                    if cand < ref_date:
                        cand = date.fromisocalendar(iso_year + 1, week_num, 1)
                    requested_date = cand
                    raw_phrase = week_m.group(0)
                    date_conf = "medium"
                    flags.append(
                        QaFlag(
                            code="AMBIGUOUS_DELIVERY_WEEK",
                            severity="warning",
                            title=f"Upræcis leveringsdato angivet ({raw_phrase})",
                            detail=(
                                f"Kunden har angivet '{raw_phrase}' uden bestemt ugedag. "
                                f"Foreløbigt sat til mandag {cand.isoformat()} — bekræft eksakt dag med kunde/speditør."
                            ),
                        )
                    )
                except ValueError:
                    pass

    # 5. Relativ dansk ugedag ("på torsdag", "i morgen")
    if requested_date is None:
        if re.search(r"\bi\s+morgen\b", combined, re.IGNORECASE):
            requested_date = ref_date + timedelta(days=1)
            raw_phrase = "i morgen"
            date_conf = "medium"
        else:
            wd_m = re.search(
                r"\b(?:på|senest|til)?\s*(mandag|tirsdag|onsdag|torsdag|fredag|lørdag|søndag)\b",
                combined,
                re.IGNORECASE,
            )
            if wd_m:
                target_wd = DANISH_WEEKDAYS[wd_m.group(1).lower()]
                delta = (target_wd - ref_date.weekday()) % 7
                if delta == 0:
                    delta = 7
                requested_date = ref_date + timedelta(days=delta)
                raw_phrase = wd_m.group(0).strip()
                date_conf = "medium"

    if requested_date is None:
        flags.append(
            QaFlag(
                code="MISSING_DELIVERY_DATE",
                severity="warning",
                title="Manglende eller uafklaret leveringsdato",
                detail="Mailen indeholder ingen entydig leveringsdato. Afklar ønsket leveringstidspunkt før frigivelse.",
            )
        )
    else:
        if requested_date.weekday() >= 5:
            flags.append(
                QaFlag(
                    code="WEEKEND_DELIVERY_DATE",
                    severity="warning",
                    title="Ønsket leveringsdato falder i en weekend",
                    detail=f"Beregnet dato {requested_date.isoformat()} er lørdag/søndag — bekræft om der ønskes mandagslevering.",
                )
            )
        if is_rush or (requested_date - ref_date).days <= 2:
            flags.append(
                QaFlag(
                    code="RUSH_DELIVERY_FLAG",
                    severity="warning",
                    title="Hasteordre / kort leveringsfrist",
                    detail=(
                        f"Ordren er markeret som hasteordre (levering '{raw_phrase or requested_date.isoformat()}'). "
                        "Kontroller lagerbeholdning og speditør-cutoff."
                    ),
                )
            )

    delivery = ParsedDelivery(
        requested_date=requested_date.isoformat() if requested_date else None,
        raw_date_phrase=raw_phrase,
        date_confidence=date_conf,
        is_rush=is_rush,
        delivery_method=delivery_method,
        delivery_address=delivery_address,
        differs_from_default_address=differs,
    )
    return (delivery, flags)


def _match_catalog_item(text: str, catalog: list[CatalogItem]) -> tuple[CatalogItem | None, str]:
    sku_m = SKU_CODE_RE.search(text)
    if sku_m:
        sku = sku_m.group(1).upper()
        for item in catalog:
            if item.sku.upper() == sku:
                return (item, f"Eksakt SKU-match ({item.sku})")
        return (None, f"Ukendt varenummer '{sku}' — findes ikke i varekatalog")

    lowered = text.lower()
    best_item: CatalogItem | None = None
    best_alias_len = 0
    for item in catalog:
        for alias in item.aliases:
            if alias.lower() in lowered and len(alias) > best_alias_len:
                best_item = item
                best_alias_len = len(alias)
    if best_item is not None:
        return (best_item, f"Katalogmatch via varetekst ('{best_item.sku}')")

    return (None, "Intet match i varekatalog")


def _extract_lines(main_body: str, catalog: list[CatalogItem]) -> tuple[list[ParsedOrderLine], list[QaFlag]]:
    parsed_lines: list[ParsedOrderLine] = []
    flags: list[QaFlag] = []
    seen_skus: dict[str, int] = {}

    for raw_line in main_body.splitlines():
        cleaned = raw_line.strip()
        if not cleaned or len(cleaned) < 4:
            continue

        is_bullet = bool(re.match(r"^[-•*]\s+", cleaned))
        has_sku = bool(SKU_CODE_RE.search(cleaned))
        has_lead_qty = bool(LEAD_QTY_RE.match(cleaned))
        has_pack_qty = bool(PACK_QTY_RE.search(cleaned))
        has_vague = bool(VAGUE_PHRASES_RE.search(cleaned))

        # Skip almindelige brødtekst-/metadata-linjer som ikke ligner varelinjer
        if METADATA_LINE_RE.match(cleaned) and not (is_bullet or has_sku or has_lead_qty or has_pack_qty):
            continue
        if not (is_bullet or has_sku or has_lead_qty or has_pack_qty):
            continue

        line_no = len(parsed_lines) + 1
        stripped = re.sub(r"^[-•*]\s+", "", cleaned).strip()

        quantity: Decimal | None = None
        unit = "STK"
        qty_note = ""

        # 1. Pakkemultiplikator (fx "2 kasser à 10 stk presfittings 22mm")
        pack_m = PACK_QTY_RE.search(stripped)
        if pack_m:
            packs = Decimal(pack_m.group("packs"))
            per_pack = Decimal(pack_m.group("per_pack"))
            quantity = packs * per_pack
            raw_unit = (pack_m.group("unit") or "stk").lower().rstrip(".")
            unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
            qty_note = f"Beregnet fra {packs} × {per_pack} {unit}"
        else:
            lead_m = LEAD_QTY_RE.match(stripped)
            if lead_m:
                quantity = Decimal(lead_m.group("qty").replace(",", "."))
                raw_unit = lead_m.group("unit").lower().rstrip(".")
                unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
            else:
                paren_m = PAREN_QTY_RE.search(stripped)
                if paren_m:
                    quantity = Decimal(paren_m.group("qty").replace(",", "."))
                    raw_unit = (paren_m.group("unit") or "stk").lower().rstrip(".")
                    unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
                else:
                    trail_m = TRAIL_QTY_RE.search(stripped)
                    if trail_m:
                        quantity = Decimal(trail_m.group("qty").replace(",", "."))
                        raw_unit = trail_m.group("unit").lower().rstrip(".")
                        unit = UNIT_NORMALIZATION.get(raw_unit, "STK")

        matched_item, match_reason = _match_catalog_item(stripped, catalog)
        if qty_note:
            match_reason = f"{match_reason} · {qty_note}"

        # Vurder linjestatus og QA-flag
        if matched_item is not None and quantity is not None and not has_vague:
            unit_to_use = matched_item.unit if unit in ("STK", "X") and matched_item.unit == "RL" else unit
            # Brug katalogets standardenhed ved eksakt match med kompatibel enhed
            if unit == matched_item.unit:
                unit_to_use = matched_item.unit
            line_total = _q2(quantity * matched_item.unit_price_dkk)
            confidence = "high" if has_sku else "medium"
            parsed_lines.append(
                ParsedOrderLine(
                    line_number=line_no,
                    sku=matched_item.sku,
                    matched_product_name=matched_item.name,
                    raw_description=stripped,
                    quantity=quantity,
                    unit=unit_to_use,
                    unit_price_dkk=matched_item.unit_price_dkk,
                    line_total_dkk=line_total,
                    confidence=confidence,
                    status="matched",
                    match_reason=match_reason,
                    source_line=cleaned,
                )
            )
            if matched_item.sku in seen_skus:
                flags.append(
                    QaFlag(
                        code="DUPLICATE_SKU",
                        severity="warning",
                        line_number=line_no,
                        title=f"Mulig duplikat-varelinje ({matched_item.sku})",
                        detail=(
                            f"Varenummer {matched_item.sku} optræder både på linje {seen_skus[matched_item.sku]} "
                            f"og linje {line_no}. Kontroller om mængderne skal lægges sammen."
                        ),
                    )
                )
            else:
                seen_skus[matched_item.sku] = line_no
        else:
            parsed_lines.append(
                ParsedOrderLine(
                    line_number=line_no,
                    sku=matched_item.sku if matched_item else None,
                    matched_product_name=matched_item.name if matched_item else None,
                    raw_description=stripped,
                    quantity=quantity,
                    unit=unit,
                    unit_price_dkk=matched_item.unit_price_dkk if matched_item else None,
                    line_total_dkk=(
                        _q2(quantity * matched_item.unit_price_dkk)
                        if (matched_item and quantity is not None)
                        else None
                    ),
                    confidence="low",
                    status="needs_review",
                    match_reason=match_reason if not has_vague else f"Vag bestillingsformulering — {match_reason}",
                    source_line=cleaned,
                )
            )
            if matched_item is None:
                flags.append(
                    QaFlag(
                        code="UNKNOWN_OR_AMBIGUOUS_ITEM",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Ukendt eller flertydig vare",
                        detail=f"Teksten '{stripped}' kunne ikke matches entydigt til et SKU i varekataloget.",
                    )
                )
            if quantity is None:
                flags.append(
                    QaFlag(
                        code="MISSING_QUANTITY",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Manglende præcis mængde",
                        detail=f"Kunne ikke udtrække entydigt antal fra '{stripped}'. Afklar mængde med kunden.",
                    )
                )
            elif has_vague and matched_item is not None:
                flags.append(
                    QaFlag(
                        code="VAGUE_ORDER_REFERENCE",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Henviser til tidligere ordre ('som sidst')",
                        detail=f"Linjen '{stripped}' henviser til historik — bekræft eksakt varenummer i ERP.",
                    )
                )

    if not parsed_lines:
        flags.append(
            QaFlag(
                code="NO_ORDER_LINES_FOUND",
                severity="critical",
                title="Ingen ordrelinjer fundet i mailteksten",
                detail="Mailen indeholder ingen genkendelige varelinjer (antal + varenummer/varenavn).",
            )
        )

    return (parsed_lines, flags)


def parse_order_email(req: ParseOrderRequest) -> ParseOrderResponse:
    """Deterministisk dansk B2B ordre-mail parser med QA-kontrol og ERP-kladde eksport."""
    catalog = get_catalog()
    customers = get_customers()

    main_body, signature = _split_body_and_signature(req.email_body)
    full_text = f"{req.subject}\n{req.email_body}"

    matched_customer = _match_customer(req.sender_email, full_text, customers)
    contact_name, contact_phone = _extract_contact_and_phone(signature, full_text)
    po_ref = _extract_po_reference(req.subject, main_body)
    mentioned_discount = _extract_discount_mention(main_body)

    qa_flags: list[QaFlag] = []

    if matched_customer is None:
        qa_flags.append(
            QaFlag(
                code="UNKNOWN_CUSTOMER",
                severity="warning",
                title="Afsender ikke matchet til eksisterende ERP-kunde",
                detail=(
                    f"Kunne ikke matche '{req.sender_email or 'ukendt afsender'}' til et debitornummer. "
                    "Tilknyt korrekt kunde før oprettelse i ERP."
                ),
            )
        )

    if po_ref is None:
        qa_flags.append(
            QaFlag(
                code="MISSING_PO_REFERENCE",
                severity="warning",
                title="Manglende rekvisitions- eller sagsnummer (PO)",
                detail="Ingen PO- eller sagsreference fundet i emnefelt eller mailtekst. Indhent reference hvis kunden kræver PO på faktura.",
            )
        )

    if mentioned_discount is not None:
        qa_flags.append(
            QaFlag(
                code="SPECIAL_DISCOUNT_MENTIONED",
                severity="warning",
                title=f"Særrabat nævnt i mail ({mentioned_discount:.1f} %)",
                detail=(
                    f"Kunden henviser til {mentioned_discount:.1f} % rabat i mailteksten. "
                    "Kontroller at projektrabat er godkendt før kladden bogføres."
                ),
            )
        )

    delivery, delivery_flags = _extract_delivery(req.subject, main_body, req.reference_date, matched_customer)
    qa_flags.extend(delivery_flags)

    lines, line_flags = _extract_lines(main_body, catalog)
    qa_flags.extend(line_flags)

    customer_out = ParsedCustomer(
        customer_number=matched_customer.customer_number if matched_customer else None,
        name=matched_customer.name if matched_customer else None,
        cvr=matched_customer.cvr if matched_customer else None,
        sender_email=req.sender_email.strip() or None,
        contact_name=contact_name,
        contact_phone=contact_phone,
        matched_in_erp=matched_customer is not None,
    )

    subtotal = sum((ln.line_total_dkk for ln in lines if ln.line_total_dkk is not None), Decimal("0.00"))
    if mentioned_discount is not None and mentioned_discount > 0:
        subtotal = _q2(subtotal * (Decimal("1") - (mentioned_discount / Decimal("100"))))
    else:
        subtotal = _q2(subtotal)
    vat_amount = _q2(subtotal * Decimal("0.25"))
    total_incl = _q2(subtotal + vat_amount)

    critical_flags = sum(1 for f in qa_flags if f.severity == "critical")
    warning_flags = sum(1 for f in qa_flags if f.severity == "warning")
    info_flags = sum(1 for f in qa_flags if f.severity == "info")
    lines_matched = sum(1 for ln in lines if ln.status == "matched")
    lines_review = sum(1 for ln in lines if ln.status != "matched")

    if critical_flags > 0 or warning_flags > 0:
        status = "qa_review_required"
        status_label_da = (
            "Kræver salgs-QA før oprettelse"
            if critical_flags > 0
            else "Klar til kladde — gennemse advarsler"
        )
        recommended_action_da = (
            "Send til intern ordre-QA (Slack/Teams eller kladde-kø) for afklaring af markerede undtagelser inden ordrebekræftelse sendes."
        )
    else:
        status = "ready_for_erp"
        status_label_da = "Klar til automatisk ERP-kladde"
        recommended_action_da = (
            "Alle felter (kunde, PO, SKU'er, mængder, leveringsdato og adresse) er valideret med 0 afvigelser. Klar til auto-oprettelse."
        )

    summary = OrderSummary(
        status=status,
        status_label_da=status_label_da,
        lines_extracted=len(lines),
        lines_matched=lines_matched,
        lines_needing_review=lines_review,
        critical_flags=critical_flags,
        warning_flags=warning_flags,
        info_flags=info_flags,
        estimated_subtotal_dkk=subtotal,
        estimated_vat_dkk=vat_amount,
        estimated_total_incl_vat_dkk=total_incl,
        recommended_action_da=recommended_action_da,
    )

    ref_iso = req.reference_date.isoformat()
    economic_draft = build_economic_order_draft(
        customer=customer_out,
        delivery=delivery,
        po_reference=po_ref,
        mentioned_discount_pct=mentioned_discount,
        summary=summary,
        lines=lines,
        qa_flags=qa_flags,
        reference_date=ref_iso,
    )
    bc_uniconta_draft = build_bc_uniconta_order_draft(
        customer=customer_out,
        delivery=delivery,
        po_reference=po_ref,
        mentioned_discount_pct=mentioned_discount,
        summary=summary,
        lines=lines,
        reference_date=ref_iso,
    )
    n8n_payload = build_n8n_webhook_payload(
        customer=customer_out,
        delivery=delivery,
        po_reference=po_ref,
        summary=summary,
        qa_flags=qa_flags,
        economic_draft=economic_draft,
        bc_uniconta_draft=bc_uniconta_draft,
        target_erp=req.target_erp,
    )

    return ParseOrderResponse(
        reference_date=ref_iso,
        po_reference=po_ref,
        mentioned_discount_pct=mentioned_discount,
        customer=customer_out,
        delivery=delivery,
        summary=summary,
        lines=lines,
        qa_flags=qa_flags,
        economic_order_draft=economic_draft,
        bc_uniconta_order_draft=bc_uniconta_draft,
        n8n_webhook_payload=n8n_payload,
    )
