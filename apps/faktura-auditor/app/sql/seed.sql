-- 100 % syntetisk dansk VVS/El-grossist rabataftale til demoformål (read-only seed).

INSERT INTO agreements (
    agreement_id,
    name,
    supplier_group,
    currency,
    expected_vat_pct,
    price_tolerance_dkk,
    price_tolerance_pct,
    allow_unagreed_charges
) VALUES (
    'AFT-2027-NORD-01',
    'VVS & El Engros Rammeaftale 2027 (Fiktiv AO/BD/Solar-stil)',
    'Nordjysk VVS-Engros & Dansk El-Grossist Nord (Fiktive)',
    'DKK',
    '25.0',
    '0.50',
    '0.5',
    0
);

INSERT INTO agreement_items (
    agreement_id,
    sku,
    name,
    category,
    unit,
    list_price_dkk,
    discount_pct,
    net_price_dkk,
    expected_vat_pct,
    economic_account
) VALUES
    ('AFT-2027-NORD-01', 'VVS-402190', 'Uponor PEX-a rør i rør 15 mm (50 m rulle)', 'VVS — Rør & slanger', 'RL', '1250.00', '52.0', '600.00', '25.0', 1310),
    ('AFT-2027-NORD-01', 'VVS-118450', 'Viega Profipress kobberbøjning 22 mm 90°', 'VVS — Fittings', 'STK', '95.00', '40.0', '57.00', '25.0', 1310),
    ('AFT-2027-NORD-01', 'VVS-773100', 'Grundfos Alpha2 25-40 180 cirkulationspumpe', 'VVS — Pumper & varme', 'STK', '2950.00', '36.0', '1888.00', '25.0', 1310),
    ('AFT-2027-NORD-01', 'VVS-309210', 'Danfoss RA-N 15 radiatorventil vinkelløb', 'VVS — Ventiler', 'STK', '310.00', '45.0', '170.50', '25.0', 1310),
    ('AFT-2027-NORD-01', 'VVS-309225', 'Danfoss Aveo termostatføler RA-klik', 'VVS — Ventiler', 'STK', '260.00', '45.0', '143.00', '25.0', 1310),
    ('AFT-2027-NORD-01', 'EL-108420', 'NOIKLX 5G2,5 mm² installationskabel (100 m)', 'El — Kabler', 'RL', '1680.00', '48.0', '873.60', '25.0', 1320),
    ('AFT-2027-NORD-01', 'EL-204115', 'LK FUGA stikkontakt 1,5M m/jord hvid', 'El — Installationsmateriel', 'STK', '165.00', '42.0', '95.70', '25.0', 1320),
    ('AFT-2027-NORD-01', 'EL-305900', 'Schneider Acti9 iC60N 16A C 3P+N automatsikring', 'El — Tavlekomponenter', 'STK', '640.00', '45.0', '352.00', '25.0', 1320),
    ('AFT-2027-NORD-01', 'EL-512040', 'SG Armaturen Junistar Soft LED 2700K mat hvid', 'El — Belysning', 'STK', '490.00', '35.0', '318.50', '25.0', 1320);

-- 100 % synthétique : contrat-cadre négoce pro France (Factur-X / Plateforme Agréée 2027, EUR, TVA 20 %)

INSERT INTO agreements (
    agreement_id,
    name,
    supplier_group,
    currency,
    expected_vat_pct,
    price_tolerance_dkk,
    price_tolerance_pct,
    allow_unagreed_charges
) VALUES (
    'AFT-2027-FR-PA-01',
    'Contrat-cadre Négoce Pro France 2027 — Factur-X / PA (Fictif)',
    'Hexagone Génie Climatique SAS (Fictif)',
    'EUR',
    '20.0',
    '0.50',
    '0.5',
    0
);

INSERT INTO agreement_items (
    agreement_id,
    sku,
    name,
    category,
    unit,
    list_price_dkk,
    discount_pct,
    net_price_dkk,
    expected_vat_pct,
    economic_account
) VALUES
    ('AFT-2027-FR-PA-01', 'FR-CVC-4021', 'Tube PER multicouche isolé Ø16 mm (couronne 100 m)', 'CVC — Tubes & réseaux', 'C62', '180.00', '45.0', '99.00', '20.0', 6071),
    ('AFT-2027-FR-PA-01', 'FR-CVC-7730', 'Circulateur chauffage classe A 25-40 180 mm', 'CVC — Pompes & chauffage', 'C62', '390.00', '35.0', '253.50', '20.0', 6071),
    ('AFT-2027-FR-PA-01', 'FR-ELE-3059', 'Disjoncteur tétrapolaire 16A courbe C 4,5/6 kA', 'Électricité — Protection', 'C62', '85.00', '40.0', '51.00', '20.0', 6072),
    ('AFT-2027-FR-PA-01', 'FR-CVC-1184', 'Raccord à sertir laiton Ø22 mm coude 90° (lot de 10)', 'CVC — Raccords', 'C62', '42.00', '30.0', '29.40', '20.0', 6071);
