from __future__ import annotations

from decimal import Decimal

from .models import CatalogItem, CustomerRecord


def get_catalog() -> list[CatalogItem]:
    """100 % syntetisk dansk B2B varekatalog til ordreparsing-demo."""
    return [
        CatalogItem(
            sku="VVS-402190",
            name="Uponor PEX-a rør i rør 15 mm (50 m rulle)",
            category="VVS — Rør",
            unit="RL",
            unit_price_dkk=Decimal("600.00"),
            aliases=["pex 15mm", "pex 15 mm", "pex 15", "pex-a 15", "rør i rør 15", "uponor pex"],
        ),
        CatalogItem(
            sku="VVS-118450",
            name="Viega Profipress kobberbøjning 22 mm 90°",
            category="VVS — Fittings",
            unit="STK",
            unit_price_dkk=Decimal("57.00"),
            pack_size=10,
            aliases=["profipress 22", "presfittings 22", "presfitting 22", "kobberbøjning 22", "viega 22", "presfittings"],
        ),
        CatalogItem(
            sku="VVS-773100",
            name="Grundfos Alpha2 25-40 180 cirkulationspumpe",
            category="VVS — Pumper",
            unit="STK",
            unit_price_dkk=Decimal("1888.00"),
            aliases=["alpha2", "alpha 2", "cirkulationspumpe", "grundfos 25-40", "grundfos pumpe"],
        ),
        CatalogItem(
            sku="VVS-309210",
            name="Danfoss RA-N 15 radiatorventil vinkelløb",
            category="VVS — Ventiler",
            unit="STK",
            unit_price_dkk=Decimal("170.50"),
            aliases=["ra-n 15", "radiatorventil 15", "radiatorventil", "danfoss ventil"],
        ),
        CatalogItem(
            sku="VVS-309225",
            name="Danfoss Aveo termostatføler RA-klik",
            category="VVS — Ventiler",
            unit="STK",
            unit_price_dkk=Decimal("143.00"),
            aliases=["aveo", "termostatføler", "ra-klik", "danfoss termostat", "termostater"],
        ),
        CatalogItem(
            sku="EL-108420",
            name="NOIKLX 5G2,5 mm² installationskabel (100 m)",
            category="El — Kabler",
            unit="RL",
            unit_price_dkk=Decimal("873.60"),
            aliases=["noiklx 5g2,5", "noiklx 5g2.5", "5g2,5", "5g2.5", "installationskabel"],
        ),
        CatalogItem(
            sku="EL-204115",
            name="LK FUGA stikkontakt 1,5M m/jord hvid",
            category="El — Installationsmateriel",
            unit="STK",
            unit_price_dkk=Decimal("95.70"),
            pack_size=10,
            aliases=["fuga stikkontakt", "lk fuga 1,5m", "stikkontakt 1,5m", "fuga 1,5", "fuga stikkontakter"],
        ),
        CatalogItem(
            sku="EL-305900",
            name="Schneider Acti9 iC60N 16A C 3P+N automatsikring",
            category="El — Tavle",
            unit="STK",
            unit_price_dkk=Decimal("352.00"),
            aliases=["ic60n", "acti9 16a", "automatsikring 16a", "3p+n 16a", "automatsikring"],
        ),
        CatalogItem(
            sku="EL-512040",
            name="SG Armaturen Junistar Soft LED 2700K mat hvid",
            category="El — Belysning",
            unit="STK",
            unit_price_dkk=Decimal("318.50"),
            aliases=["junistar soft", "junistar", "led spot 2700k", "sg led"],
        ),
        CatalogItem(
            sku="IND-604100",
            name="Rustfri spændebånd 20-32 mm (æske á 50 stk)",
            category="Industri — Montage",
            unit="ÆSK",
            unit_price_dkk=Decimal("185.00"),
            aliases=["spændebånd 20-32", "rustfri spændebånd", "spændebånd"],
        ),
    ]


def get_customers() -> list[CustomerRecord]:
    """100 % syntetisk dansk B2B kundekartotek."""
    return [
        CustomerRecord(
            customer_number="K-1042",
            name="Fjordens VVS & Klimateknik ApS (Fiktiv)",
            cvr="DK10000099",
            email_domain="fjordensvvs-demo.dk",
            default_address="Håndværkervej 8, 9000 Aalborg",
            payment_terms="Netto 30 dage",
        ),
        CustomerRecord(
            customer_number="K-1088",
            name="Limfjord El & Automation A/S (Fiktiv)",
            cvr="DK10000077",
            email_domain="limfjordel-demo.dk",
            default_address="Transformervej 22, 9200 Aalborg SV",
            payment_terms="Netto 30 dage",
        ),
        CustomerRecord(
            customer_number="K-1120",
            name="Jysk Industri & Montage ApS (Fiktiv)",
            cvr="DK10000055",
            email_domain="jyskmontage-demo.dk",
            default_address="Fabriksvej 4, 8900 Randers C",
            payment_terms="Netto 14 dage",
        ),
    ]
