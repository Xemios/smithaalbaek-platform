from __future__ import annotations

SAMPLE_EMAILS = [
    {
        "id": "vvs-byggeplads-hasteordre",
        "label": "Rodet mobilmail — VVS hasteordre til byggeplads",
        "label_en": "Messy mobile email — urgent jobsite plumbing order",
        "badge": "QA påkrævet",
        "badge_en": "QA Required",
        "description": "Blandede SKU'er, pakkemultiplikator (2 kasser à 10), hastelevering til byggeplads, manglende PO-nr. og ukendt varelinje.",
        "description_en": "Mixed SKUs, pack multiplier (2 cases of 10), urgent jobsite delivery, missing PO, and ambiguous line item.",
        "sender_email": "mikkel@fjordensvvs-demo.dk",
        "subject": "Hasteordre til pladsen torsdag morgen!!",
        "reference_date": "2027-01-04",
        "email_body": (
            "Hej ordre,\n\n"
            "Vi står og mangler lidt stumper ude på pladsen, kan I sende følgende senest på torsdag kl. 07:30? Det haster!!\n\n"
            "- 3 ruller pex 15mm\n"
            "- 2 kasser à 10 stk presfittings 22mm\n"
            "- 1 stk VVS-773100 Grundfos pumpe\n"
            "- en pose af de grønne pakninger (dem vi fik sidst)\n\n"
            "Skal leveres direkte på byggepladsen: Industrivej 14, 9000 Aalborg.\n"
            "Ring til mig på 24 88 19 40 når chaufføren er der.\n\n"
            "Mvh\n"
            "Mikkel Sørensen\n"
            "Fjordens VVS & Klimateknik ApS\n"
            "Sendt fra min iPhone"
        ),
    },
    {
        "id": "el-projektrabat-ugelevering",
        "label": "El-installatør — projektrabat, uge-levering & vag linje",
        "label_en": "Electrical contractor — project discount, week delivery & vague line",
        "badge": "Advarsler",
        "badge_en": "Warnings",
        "description": "Indeholder sagsnr. (SAG-2027-014), uge-levering (uge 3), nævnt 12 % projektrabat og en linje med 'samme som sidst'.",
        "description_en": "Includes job ref (SAG-2027-014), ISO week 3 delivery, mentioned 12% project discount, and a 'same as last time' item.",
        "sender_email": "indkoeb@limfjordel-demo.dk",
        "subject": "Bestilling til tavleopgave — ref. SAG-2027-014",
        "reference_date": "2027-01-04",
        "email_body": (
            "Hej,\n\n"
            "Hermed bestilling til vores opgave ref. SAG-2027-014.\n"
            "Husk venligst vores 12 % projektrabat som aftalt med salgsafdelingen.\n\n"
            "Varer:\n"
            "• 4 rl EL-108420 NOIKLX 5G2,5\n"
            "• 25 stk LK FUGA stikkontakt 1,5M\n"
            "• 6 stk EL-305900 automatsikring 16A\n"
            "• 12 stk Junistar Soft LED 2700K\n"
            "• Samme kabeltromle som sidst (2 stk)\n\n"
            "Ønsket levering: i uge 3 til vores lager på Transformervej 22, 9200 Aalborg SV.\n\n"
            "Venlig hilsen\n"
            "Lene Kristensen\n"
            "Tlf.: +45 98 11 44 20\n"
            "Limfjord El & Automation A/S"
        ),
    },
    {
        "id": "ren-b2b-genbestilling",
        "label": "Ren B2B-genbestilling — klar til auto-ERP kladde",
        "label_en": "Clean B2B reorder — ready for auto-ERP draft",
        "badge": "Klar til ERP",
        "badge_en": "Ready for ERP",
        "description": "Komplet kunde, gyldigt PO-nr., præcise varenumre, mængder, konkret leveringsdato og fast leveringsadresse (0 kritiske flag).",
        "description_en": "Verified customer, PO ref, exact SKUs, quantities, concrete delivery date, and standard address (0 critical flags).",
        "sender_email": "lager@jyskmontage-demo.dk",
        "subject": "Indkøbsordre PO-2027-8841",
        "reference_date": "2027-01-04",
        "email_body": (
            "Hej kundeservice,\n\n"
            "Vi vil gerne bestille følgende til lageropfyldning:\n"
            "Kundenr.: K-1120\n"
            "Rekvisitionsnr.: PO-2027-8841\n\n"
            "10 stk VVS-309210\n"
            "10 stk VVS-309225\n"
            "4 æsk IND-604100\n\n"
            "Ønsket leveringsdato: 12. januar 2027\n"
            "Leveringsadresse: Fabriksvej 4, 8900 Randers C\n\n"
            "Med venlig hilsen\n"
            "Henrik Holm\n"
            "Jysk Industri & Montage ApS\n"
            "Tlf. 86 42 10 90"
        ),
    },
    {
        "id": "fr-en-export-b2b-order",
        "label": "Eksport-ordre (FR/EN) — EAN-13 & pakkemultiplikator",
        "label_en": "Export order (FR/EN) — EAN-13 & pack multiplier",
        "badge": "Klar til ERP",
        "badge_en": "Ready for ERP",
        "description": "Fransk/engelsk B2B-eksportmail fra Lyon med EAN-13 stregkode, numerisk art.nr. og fransk pakkemultiplikator (2 cartons de 10 pcs).",
        "description_en": "French/English B2B export email from Lyon using EAN-13 barcode, numeric article code, and pack multiplier (2 cartons de 10 pcs).",
        "sender_email": "achats@lyonthermique-demo.fr",
        "subject": "Bon de commande PO-FR-2027-0412 — Aarhus Export",
        "reference_date": "2027-01-04",
        "email_body": (
            "Bonjour,\n\n"
            "Please find below our restock order (Bon de commande: PO-FR-2027-0412):\n\n"
            "- 2 pcs EAN 5701234773100 (pompe de circulation)\n"
            "- 2 cartons de 10 pcs coude cuivre 22\n"
            "- 10 pcs Art. 3092104 (vanne thermostatique)\n\n"
            "Livraison souhaitée: 14 janvier 2027\n"
            "Adresse de livraison: 18 Rue de la République, 69002 Lyon, France\n\n"
            "Cordialement,\n"
            "Claire Moreau\n"
            "Lyon Thermique Distribution SAS"
        ),
    },
]
