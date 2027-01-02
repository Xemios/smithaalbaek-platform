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
    "jan": 1, "januar": 1, "january": 1, "janvier": 1,
    "feb": 2, "februar": 2, "february": 2, "février": 2, "fevrier": 2,
    "mar": 3, "marts": 3, "march": 3, "mars": 3,
    "apr": 4, "april": 4, "avril": 4,
    "maj": 5, "may": 5, "mai": 5,
    "jun": 6, "juni": 6, "june": 6, "juin": 6,
    "jul": 7, "juli": 7, "july": 7, "juillet": 7,
    "aug": 8, "august": 8, "août": 8, "aout": 8,
    "sep": 9, "sept": 9, "september": 9, "septembre": 9,
    "okt": 10, "oktober": 10, "oct": 10, "october": 10, "octobre": 10,
    "nov": 11, "november": 11, "novembre": 11,
    "dec": 12, "december": 12, "décembre": 12, "decembre": 12,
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
    "pcs": "STK", "pc": "STK", "pce": "STK", "pces": "STK",
    "piece": "STK", "pieces": "STK", "pièce": "STK", "pièces": "STK",
    "unit": "STK", "units": "STK", "unité": "STK", "unités": "STK",
    "rl": "RL", "rl.": "RL", "rulle": "RL", "ruller": "RL",
    "roll": "RL", "rolls": "RL", "rouleau": "RL", "rouleaux": "RL",
    "m": "M", "meter": "M", "meters": "M", "mètre": "M", "mètres": "M",
    "æsk": "ÆSK", "æske": "ÆSK", "æsker": "ÆSK", "pk": "PK", "pakke": "PK", "pakker": "PK",
    "box": "ÆSK", "boxes": "ÆSK", "boîte": "ÆSK", "boîtes": "ÆSK", "boite": "ÆSK", "boites": "ÆSK",
    "kasse": "KASSE", "kasser": "KASSE", "ks": "KASSE",
    "carton": "KASSE", "cartons": "KASSE", "case": "KASSE", "cases": "KASSE",
    "pack": "PK", "packs": "PK", "colis": "KASSE",
}

SIGNATURE_MARKERS = re.compile(
    r"^\s*(?:---+|_{2,}|(?:med\s+venlig\s+hilsen|venlig\s+hilsen|mvh\.?|bedste\s+hilsner|sendt\s+fra\s+min|best\s+regards|kind\s+regards|regards,|cordialement|bien\s+cordialement|envoyé\s+de\s+mon)\b)",
    re.IGNORECASE,
)

METADATA_LINE_RE = re.compile(
    r"^\s*(kundenr\.?|kunde|rekvisitionsnr\.?|rekvisition|po[\s-]?nr\.?|bon\s+de\s+commande|purchase\s+order|ønsket\s+levering|leveringsdato|leveringsadresse|leveres|adresse(?:\s+de\s+livraison)?|delivery\s+address|requested\s+delivery|livraison\s+souhaitée|tlf\.?|tél\.?|telefon|mobil|husk\s+venligst|ring\s+til|skal\s+leveres|hej|kære|bonjour|hi\b|hello\b|hermed|vi\s+vil\s+gerne|vi\s+står|varer:?|articles:?|items:?|client:?)\b",
    re.IGNORECASE,
)

VAGUE_PHRASES_RE = re.compile(
    r"\b(samme\s+som\s+sidst|dem\s+vi\s+fik\s+sidst|som\s+sidst|et\s+par|en\s+pose|lidt\s+ekstra|som\s+aftalt|sædvanlige|same\s+as\s+last\s+time|comme\s+la\s+dernière\s+fois)\b",
    re.IGNORECASE,
)

SKU_CODE_RE = re.compile(r"\b((?:VVS|EL|IND|SKU)-\d{4,8})\b", re.IGNORECASE)
EAN_CODE_RE = re.compile(r"\b(\d{13})\b")
FLEX_ARTICLE_RE = re.compile(
    r"\b(?:art\.?|ref\.?|varenr\.?|item(?:\s*no\.?)?|ean)\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{4,14})\b",
    re.IGNORECASE,
)

PACK_QTY_RE = re.compile(
    r"(?P<packs>\d+)\s*(?P<pack_unit>kasser|kasse|ks\.?|pakker|pakke|pk\.?|æsker|æske|cartons|carton|cases|case|boxes|box|boîtes|boîte|boites|boite)\s*(?:à|a|á|x|med|de|of)\s*(?P<per_pack>\d+)\s*(?P<unit>stk\.?|ruller|rulle|rl\.?|pcs\.?|pc\.?|pces?\.?|pièces?|pieces?|units?|rolls?|rouleaux?|m)?",
    re.IGNORECASE,
)

MULT_QTY_RE = re.compile(
    r"(?:^|[\s•*-])(?P<packs>\d+)\s*[x×]\s*(?P<per_pack>\d+)\s*(?P<unit>stk\.?|ruller|rulle|rl\.?|æsker|æske|æsk\.?|pcs\.?|pces?\.?|pièces?|pieces?|rolls?|m)?\b",
    re.IGNORECASE,
)

NEG_QTY_RE = re.compile(
    r"^(?:[-•*]\s+)?-(?P<qty>\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|stykker|styk|ruller|rulle|rl\.?|æsker|æske|æsk\.?|pakker|pakke|pk\.?|kasser|kasse|ks\.?|pcs\.?|pc\.?|pces?\.?|pièces?|pieces?|rolls?|rouleaux?|cartons?|cases?|boxes|box|boîtes?|boites?|meter|m)\b",
    re.IGNORECASE,
)

LEAD_QTY_RE = re.compile(
    r"^(?:[-•*]\s+)?(?P<qty>\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|stykker|styk|ruller|rulle|rl\.?|æsker|æske|æsk\.?|pakker|pakke|pk\.?|kasser|kasse|ks\.?|pcs\.?|pc\.?|pces?\.?|pièces?|pieces?|units?|rolls?|rouleaux?|cartons?|cases?|boxes|box|boîtes?|boites?|meter|m|x)\b\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

PAREN_QTY_RE = re.compile(
    r"\(\s*(?P<qty>\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|rl\.?|ruller|æsk\.?|pk\.?|kasser|pcs\.?|pièces?|boxes|cartons)?\s*\)",
    re.IGNORECASE,
)

TRAIL_QTY_RE = re.compile(
    r"\b(?P<qty>\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s*(?P<unit>stk\.?|rl\.?|ruller|rulle|æsker|æske|æsk\.?|pk\.?|kasser|kasse|pcs\.?|pces?\.?|pièces?|pieces?|rolls?|rouleaux?|cartons?|cases?|boxes|boîtes?)\b",
    re.IGNORECASE,
)


def _parse_danish_qty(raw: str) -> Decimal:
    """Konverterer danske mængdetal korrekt (fx '1.000' -> 1000, '1.250,5' -> 1250.5, '2,5' -> 2.5)."""
    s = raw.strip()
    if "." in s and "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        s = s.replace(".", "")
    else:
        s = s.replace(",", ".")
    return Decimal(s)


def _is_danish_holiday(d: date) -> str | None:
    fixed = {
        (1, 1): "Nytårsdag",
        (12, 24): "Juleaftensdag",
        (12, 25): "1. juledag",
        (12, 26): "2. juledag",
        (12, 31): "Nytårsaftensdag",
    }
    return fixed.get((d.month, d.day))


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
) -> tuple[CustomerRecord | None, str]:
    email_lower = sender_email.strip().lower()
    if "@" in email_lower:
        domain = email_lower.split("@", 1)[1]
        for cust in customers:
            if cust.email_domain.lower() == domain:
                return (cust, "email_domain")

    cust_no_match = re.search(r"\b(K-\d{3,6})\b", full_text, re.IGNORECASE)
    if cust_no_match:
        code = cust_no_match.group(1).upper()
        for cust in customers:
            if cust.customer_number.upper() == code:
                return (cust, "customer_number")

    full_lower = full_text.lower()
    for cust in customers:
        short_name = cust.name.replace(" (Fiktiv)", "").lower()
        if short_name in full_lower:
            return (cust, "name_text")
    return (None, "none")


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
        r"(?:rekvisitionsnr\.?|rekvisition|bon\s+de\s+commande|purchase\s+order|po[\s-]?nr\.?|indkøbsordre|ordre[\s-]?ref\.?|sagsnr\.?|ref\.?)[:\s#]*([A-ZÆØÅ0-9][A-ZÆØÅ0-9/_-]{2,24})",
        r"\b((?:PO|SAG|REK)(?:-[A-Z]{2})?-\d{4}-\d{2,6})\b",
    ):
        match = re.search(pattern, combined, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip(".,;:")
            if re.fullmatch(r"(?:19|20)\d{2}", candidate):
                continue
            if any(ch.isdigit() for ch in candidate):
                return candidate.upper()
    return None


def _extract_discount_mention(text: str) -> Decimal | None:
    match = re.search(
        r"(\d+(?:[.,]\d+)?)\s*%\s*(?:[a-zæøåé]+\s+){0,2}(?:projekt|mængde|kunde|sær|ekstra|fast)?-?\s*rabat",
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

    # Dansk gadeadresse (4 cifre) eller europæisk/fransk adresse (fx "18 Rue de la République, 69002 Lyon, France")
    addr_match = re.search(
        r"((?:\d+\.\s+[A-ZÆØÅÉa-zæøåé.-]+\s+[A-ZÆØÅÉa-zæøåé.-]+|[A-ZÆØÅÉ][a-zæøåéA-ZÆØÅÉ.-]+(?:\s+[A-ZÆØÅÉa-zæøåé.-]+){0,3})\s+\d{1,4}[A-Za-z]?(?:,\s*\d+\.?\s*(?:tv|th|mf))?,\s*\d{4}\s+[A-ZÆØÅÉ][a-zæøåéA-ZÆØÅÉ-]+(?:\s+(?:[A-ZÆØÅ]{1,2}|[A-ZÆØÅÉ][a-zæøåé]+))?)",
        main_body,
    )
    if not addr_match:
        addr_match = re.search(
            r"(\d{1,4}\s+[A-ZÆØÅÉa-zæøåé'’-]+(?:\s+[A-ZÆØÅÉa-zæøåé'’-]+){1,5},\s*\d{5}\s+[A-ZÆØÅÉa-zæøåé-]+(?:,\s*[A-Za-z]+)?)",
            main_body,
        )
    delivery_address: str | None = None
    if addr_match:
        delivery_address = re.sub(r"\s+", " ", addr_match.group(1)).strip(" .")
        delivery_address = re.sub(
            r"^(?:leveres\s+til|leveres\s+på|levering\s+til|leveringsadresse:?|adresse\s+de\s+livraison:?|delivery\s+address:?|sendes\s+til|til\s+vores\s+lager\s+på|på\s+byggepladsen|på|til|ved|adresse:?)\s+",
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

    # 2. Dansk/engelsk/fransk tekst-dato (12. januar 2027 / 14 janvier 2027 / 14 Jan 2027)
    if requested_date is None:
        dk_text_m = re.search(
            r"\b(\d{1,2})\.?\s+(januar|january|janvier|jan|februar|february|février|fevrier|feb|marts|march|mars|mar|april|avril|apr|maj|may|mai|juni|june|juin|jun|juli|july|juillet|jul|august|août|aout|aug|september|septembre|sept|sep|oktober|october|octobre|okt|oct|november|novembre|nov|december|décembre|decembre|dec)(?:\s+(20\d{2}))?\b",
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

    # 3. Dansk numerisk dato (d. 15/1, d. 05-01-2027 eller 15/01-2027)
    if requested_date is None:
        dk_num_m = re.search(
            r"(?:d\.?\s*|den\s+|leveringsdato[:\s]+|senest\s+d\.?\s*)(\d{1,2})[/. -](\d{1,2})(?:[/. -](20\d{2}))?\b",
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

    # 4. Ugenummer ("i uge 3", "i uge 53") eller "næste uge"
    if requested_date is None:
        week_m = re.search(r"\buge\s+(\d{1,2})\b", combined, re.IGNORECASE)
        if week_m:
            week_num = int(week_m.group(1))
            if 1 <= week_num <= 53:
                ref_iso = ref_date.isocalendar()
                cand: date | None = None
                try:
                    cand_same = date.fromisocalendar(ref_iso.year, week_num, 1)
                    # Behold indeværende uge (fx uge 53 på 31. dec 2026) i stedet for at hoppe til et ugyldigt 2027-W53
                    if week_num == ref_iso.week:
                        cand = max(cand_same, ref_date)
                    elif cand_same < ref_date:
                        try:
                            cand = date.fromisocalendar(ref_iso.year + 1, week_num, 1)
                        except ValueError:
                            cand = cand_same
                    else:
                        cand = cand_same
                except ValueError:
                    try:
                        cand = date.fromisocalendar(ref_iso.year + 1, week_num, 1)
                    except ValueError:
                        cand = None
                if cand is not None:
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
                                f"Foreløbigt sat til {cand.isoformat()} — bekræft eksakt dag med kunde/speditør."
                            ),
                        )
                    )
        elif re.search(r"\bnæste\s+uge\b", combined, re.IGNORECASE):
            days_to_next_mon = 7 - ref_date.weekday()
            cand = ref_date + timedelta(days=days_to_next_mon)
            requested_date = cand
            raw_phrase = "næste uge"
            date_conf = "medium"
            flags.append(
                QaFlag(
                    code="AMBIGUOUS_DELIVERY_WEEK",
                    severity="warning",
                    title="Upræcis leveringsdato angivet (næste uge)",
                    detail=(
                        f"Kunden har angivet 'næste uge' uden bestemt ugedag. "
                        f"Foreløbigt sat til mandag {cand.isoformat()} — bekræft eksakt dag med kunde/speditør."
                    ),
                )
            )

    # 5. Relativ dansk ugedag ("i dag", "i morgen", "på torsdag", "næste mandag")
    if requested_date is None:
        if re.search(r"\bi\s+dag\b", combined, re.IGNORECASE):
            requested_date = ref_date
            raw_phrase = "i dag"
            date_conf = "medium"
        elif re.search(r"\bi\s+morgen\b", combined, re.IGNORECASE):
            requested_date = ref_date + timedelta(days=1)
            raw_phrase = "i morgen"
            date_conf = "medium"
        else:
            wd_m = re.search(
                r"\b(?:næste\s+|på\s+|senest\s+|til\s+)?(mandag|tirsdag|onsdag|torsdag|fredag|lørdag|søndag)\b",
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
        if requested_date < ref_date:
            flags.append(
                QaFlag(
                    code="PAST_DELIVERY_DATE",
                    severity="critical",
                    title="Ønsket leveringsdato ligger i fortiden",
                    detail=(
                        f"Datoen {requested_date.isoformat()} ligger før modtagelsesdatoen {ref_date.isoformat()} "
                        "— kontroller årstal eller tastefejl med kunden."
                    ),
                )
            )
        else:
            holiday_name = _is_danish_holiday(requested_date)
            if holiday_name:
                flags.append(
                    QaFlag(
                        code="HOLIDAY_DELIVERY_DATE",
                        severity="warning",
                        title=f"Ønsket leveringsdato er en helligdag ({holiday_name})",
                        detail=f"Datoen {requested_date.isoformat()} er {holiday_name} — bekræft næste mulige hverdag.",
                    )
                )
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
                            "Kontroller lagerbeholdning og speditørens indleveringsfrist."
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

    # Fleksibel EAN-13-stregkode eller eksplicit artikelnummer (Art. / Ref. / Varenr.)
    ean_m = EAN_CODE_RE.search(text)
    if ean_m:
        ean = ean_m.group(1)
        for item in catalog:
            if any(a.strip() == ean for a in item.aliases):
                return (item, f"Eksakt EAN-13 match ({ean} → {item.sku})")
        return (None, f"Ukendt EAN-13 '{ean}' — findes ikke i varekatalog")

    flex_m = FLEX_ARTICLE_RE.search(text)
    if flex_m:
        code = flex_m.group(1).strip().lower()
        for item in catalog:
            if item.sku.lower() == code or any(a.lower() == code for a in item.aliases):
                return (item, f"Eksakt varenr.-match ({flex_m.group(1)} → {item.sku})")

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
        has_neg_qty = bool(NEG_QTY_RE.match(cleaned))
        has_sku = bool(SKU_CODE_RE.search(cleaned) or EAN_CODE_RE.search(cleaned))
        has_lead_qty = bool(LEAD_QTY_RE.match(cleaned))
        has_pack_qty = bool(PACK_QTY_RE.search(cleaned))
        has_mult_qty = bool(MULT_QTY_RE.search(cleaned))
        has_vague = bool(VAGUE_PHRASES_RE.search(cleaned))

        # Skip almindelige brødtekst-/metadata-linjer som ikke ligner varelinjer
        if METADATA_LINE_RE.match(cleaned) and not (is_bullet or has_neg_qty or has_sku or has_lead_qty or has_pack_qty or has_mult_qty):
            continue
        if not (is_bullet or has_neg_qty or has_sku or has_lead_qty or has_pack_qty or has_mult_qty):
            continue

        line_no = len(parsed_lines) + 1
        stripped = cleaned if has_neg_qty else re.sub(r"^[-•*]\s+", "", cleaned).strip()

        # Check for multiple distinct SKUs on a single line (forhindrer tavst tab af vare nr. 2)
        all_skus_on_line = list(dict.fromkeys(m.upper() for m in SKU_CODE_RE.findall(stripped)))
        has_multiple_skus = len(all_skus_on_line) > 1

        quantity: Decimal | None = None
        unit = "STK"
        qty_note = ""
        pack_count: Decimal | None = None
        pack_container_unit: str | None = None
        is_negative_qty = False

        # 0. Negativ mængde (fx "-5 stk VVS-773100")
        neg_m = NEG_QTY_RE.match(cleaned)
        if neg_m:
            is_negative_qty = True
            quantity = -_parse_danish_qty(neg_m.group("qty"))
            raw_unit = neg_m.group("unit").lower().rstrip(".")
            unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
        else:
            # 1. Pakkemultiplikator ("2 kasser à 10 stk" / "2 æsker à 50 stk")
            pack_m = PACK_QTY_RE.search(stripped)
            if pack_m:
                pack_count = Decimal(pack_m.group("packs"))
                per_pack = Decimal(pack_m.group("per_pack"))
                pack_container_unit = UNIT_NORMALIZATION.get(pack_m.group("pack_unit").lower().rstrip("."), "KASSE")
                quantity = pack_count * per_pack
                raw_unit = (pack_m.group("unit") or "stk").lower().rstrip(".")
                unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
                qty_note = f"Beregnet fra {pack_count} × {per_pack} {unit}"
            else:
                # 1b. "2 x 10 stk" / "2x10 stk"
                mult_m = MULT_QTY_RE.search(stripped)
                if mult_m:
                    packs = Decimal(mult_m.group("packs"))
                    per_pack = Decimal(mult_m.group("per_pack"))
                    quantity = packs * per_pack
                    raw_unit = (mult_m.group("unit") or "stk").lower().rstrip(".")
                    unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
                    qty_note = f"Beregnet fra {packs} × {per_pack} {unit}"
                else:
                    lead_m = LEAD_QTY_RE.match(stripped)
                    if lead_m:
                        quantity = _parse_danish_qty(lead_m.group("qty"))
                        raw_unit = lead_m.group("unit").lower().rstrip(".")
                        unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
                    else:
                        paren_m = PAREN_QTY_RE.search(stripped)
                        if paren_m:
                            quantity = _parse_danish_qty(paren_m.group("qty"))
                            raw_unit = (paren_m.group("unit") or "stk").lower().rstrip(".")
                            unit = UNIT_NORMALIZATION.get(raw_unit, "STK")
                        else:
                            trail_m = TRAIL_QTY_RE.search(stripped)
                            if trail_m:
                                quantity = _parse_danish_qty(trail_m.group("qty"))
                                raw_unit = trail_m.group("unit").lower().rstrip(".")
                                unit = UNIT_NORMALIZATION.get(raw_unit, "STK")

        matched_item, match_reason = _match_catalog_item(stripped, catalog)

        # Justér pakke-/æskemængde mod katalogets prisenhed
        unit_mismatch = False
        if matched_item is not None and quantity is not None and not is_negative_qty and quantity > 0:
            if pack_count is not None and pack_container_unit == matched_item.unit:
                # Fx "2 æsker à 50 stk IND-604100" hvor kataloget prissætter pr. ÆSK
                quantity = pack_count
                unit = matched_item.unit
                qty_note = f"Fortolket som {pack_count} {matched_item.unit} (katalog prissætter pr. {matched_item.unit})"
            elif pack_count is None and unit in ("KASSE", "PK", "ÆSK") and matched_item.unit == "STK" and matched_item.pack_size > 1:
                orig_qty, orig_unit = quantity, unit
                quantity = orig_qty * Decimal(matched_item.pack_size)
                unit = matched_item.unit
                qty_note = f"Omregnet fra {orig_qty} {orig_unit} × {matched_item.pack_size} stk/pakke"
                flags.append(
                    QaFlag(
                        code="PACK_SIZE_ASSUMED",
                        severity="warning",
                        line_number=line_no,
                        title=f"Linje {line_no}: Pakkestørrelse antaget ({matched_item.sku})",
                        detail=(
                            f"Kunden skrev {orig_qty} {orig_unit} uden stykantal — omregnet med katalogets "
                            f"pakkestørrelse ({matched_item.pack_size} stk) til {quantity} {unit}. Bekræft antal."
                        ),
                    )
                )
            elif unit != matched_item.unit:
                unit_mismatch = True

        if qty_note:
            match_reason = f"{match_reason} · {qty_note}"

        invalid_qty = quantity is not None and quantity <= Decimal("0")

        # Vurder linjestatus og QA-flag
        if (
            matched_item is not None
            and quantity is not None
            and not invalid_qty
            and not has_vague
            and not unit_mismatch
            and not has_multiple_skus
        ):
            line_total = _q2(quantity * matched_item.unit_price_dkk)
            confidence = "high" if has_sku else "medium"
            parsed_lines.append(
                ParsedOrderLine(
                    line_number=line_no,
                    sku=matched_item.sku,
                    matched_product_name=matched_item.name,
                    raw_description=stripped,
                    quantity=quantity,
                    unit=matched_item.unit,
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
            reason_parts = [match_reason]
            if has_vague:
                reason_parts.insert(0, "Vag bestillingsformulering")
            if unit_mismatch and matched_item:
                reason_parts.insert(0, f"Enhedsafvigelse ({unit} vs. katalog {matched_item.unit})")
            if invalid_qty:
                reason_parts.insert(0, f"Ugyldigt antal ({quantity})")
            if has_multiple_skus:
                reason_parts.insert(0, f"Flere SKU'er på samme linje ({', '.join(all_skus_on_line)})")

            parsed_lines.append(
                ParsedOrderLine(
                    line_number=line_no,
                    sku=matched_item.sku if (matched_item and not has_multiple_skus) else None,
                    matched_product_name=matched_item.name if (matched_item and not has_multiple_skus) else None,
                    raw_description=stripped,
                    quantity=quantity,
                    unit=unit,
                    unit_price_dkk=matched_item.unit_price_dkk if (matched_item and not unit_mismatch and not has_multiple_skus) else None,
                    line_total_dkk=None,
                    confidence="low",
                    status="needs_review",
                    match_reason=" — ".join(reason_parts),
                    source_line=cleaned,
                )
            )
            if has_multiple_skus:
                flags.append(
                    QaFlag(
                        code="MULTIPLE_SKUS_ON_LINE",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Flere varenumre på samme linje ({', '.join(all_skus_on_line)})",
                        detail=f"Linjen '{stripped}' indeholder flere varenumre — opdel i separate ordrelinjer før ERP-oprettelse.",
                    )
                )
            elif matched_item is None:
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
            elif is_negative_qty:
                flags.append(
                    QaFlag(
                        code="NEGATIVE_QUANTITY",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Negativt antal ({quantity})",
                        detail=f"Linjen '{stripped}' angiver et negativt antal — kontroller om der er tale om kreditering eller tastefejl.",
                    )
                )
            elif invalid_qty:
                flags.append(
                    QaFlag(
                        code="INVALID_QUANTITY",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Antal er 0 eller ugyldigt",
                        detail=f"Linjen '{stripped}' har mængde {quantity} — kan ikke oprettes som gyldig ordrelinje.",
                    )
                )
            if unit_mismatch and matched_item is not None:
                price_dk = f"{matched_item.unit_price_dkk:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
                flags.append(
                    QaFlag(
                        code="UNIT_MISMATCH",
                        severity="critical",
                        line_number=line_no,
                        title=f"Linje {line_no}: Enhed '{unit}' matcher ikke katalogets '{matched_item.unit}' ({matched_item.sku})",
                        detail=(
                            f"{matched_item.sku} ({matched_item.name}) prissættes pr. {matched_item.unit} "
                            f"({price_dk} kr.), men mailen bestiller i '{unit}'. "
                            "Bekræft korrekt antal og enhed for at undgå fejlprissætning."
                        ),
                    )
                )
            if has_vague and matched_item is not None:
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

    matched_customer, match_source = _match_customer(req.sender_email, full_text, customers)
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
    elif match_source != "email_domain" and "@" in req.sender_email:
        sender_dom = req.sender_email.strip().lower().split("@", 1)[1]
        if sender_dom and sender_dom != matched_customer.email_domain.lower():
            qa_flags.append(
                QaFlag(
                    code="CUSTOMER_DOMAIN_MISMATCH",
                    severity="warning",
                    title="Afsender-domæne afviger fra kundens registrerede domæne",
                    detail=(
                        f"Kunden '{matched_customer.name}' blev genkendt fra mailteksten, men afsenderdomænet "
                        f"'{sender_dom}' matcher ikke stamdomænet '{matched_customer.email_domain}'."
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

    valid_discount = False
    if mentioned_discount is not None:
        if mentioned_discount > Decimal("100") or mentioned_discount < Decimal("0"):
            qa_flags.append(
                QaFlag(
                    code="INVALID_DISCOUNT_PERCENT",
                    severity="critical",
                    title=f"Ugyldig rabatsats nævnt i mail ({mentioned_discount:.1f} %)",
                    detail=(
                        f"Rabatsatsen {mentioned_discount:.1f} % overstiger 100 % og er ikke fratrukket totalen. "
                        "Afklar korrekt rabat med salg/kunde."
                    ),
                )
            )
        elif mentioned_discount > Decimal("0"):
            valid_discount = True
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

    subtotal = sum(
        (ln.line_total_dkk for ln in lines if ln.status == "matched" and ln.line_total_dkk is not None),
        Decimal("0.00"),
    )
    if valid_discount and mentioned_discount is not None:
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
