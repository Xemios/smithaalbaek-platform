from __future__ import annotations

from decimal import Decimal

from .models import AgreementItem, DiscountAgreement


def get_default_agreement() -> DiscountAgreement:
    """100% syntetisk dansk VVS/El-grossist rabataftale til demoformål."""
    return DiscountAgreement(
        agreement_id="AFT-2027-NORD-01",
        name="VVS & El Engros Rammeaftale 2027 (Fiktiv AO/BD/Solar-stil)",
        supplier_group="Nordjysk VVS-Engros & Dansk El-Grossist Nord (Fiktive)",
        currency="DKK",
        expected_vat_pct=Decimal("25.0"),
        price_tolerance_dkk=Decimal("0.50"),
        price_tolerance_pct=Decimal("0.5"),
        allow_unagreed_charges=False,
        items=[
            AgreementItem(
                sku="VVS-402190",
                name="Uponor PEX-a rør i rør 15 mm (50 m rulle)",
                category="VVS — Rør & slanger",
                unit="RL",
                list_price_dkk=Decimal("1250.00"),
                discount_pct=Decimal("52.0"),
                net_price_dkk=Decimal("600.00"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1310,
            ),
            AgreementItem(
                sku="VVS-118450",
                name="Viega Profipress kobberbøjning 22 mm 90°",
                category="VVS — Fittings",
                unit="STK",
                list_price_dkk=Decimal("95.00"),
                discount_pct=Decimal("40.0"),
                net_price_dkk=Decimal("57.00"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1310,
            ),
            AgreementItem(
                sku="VVS-773100",
                name="Grundfos Alpha2 25-40 180 cirkulationspumpe",
                category="VVS — Pumper & varme",
                unit="STK",
                list_price_dkk=Decimal("2950.00"),
                discount_pct=Decimal("36.0"),
                net_price_dkk=Decimal("1888.00"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1310,
            ),
            AgreementItem(
                sku="VVS-309210",
                name="Danfoss RA-N 15 radiatorventil vinkelløb",
                category="VVS — Ventiler",
                unit="STK",
                list_price_dkk=Decimal("310.00"),
                discount_pct=Decimal("45.0"),
                net_price_dkk=Decimal("170.50"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1310,
            ),
            AgreementItem(
                sku="VVS-309225",
                name="Danfoss Aveo termostatføler RA-klik",
                category="VVS — Ventiler",
                unit="STK",
                list_price_dkk=Decimal("260.00"),
                discount_pct=Decimal("45.0"),
                net_price_dkk=Decimal("143.00"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1310,
            ),
            AgreementItem(
                sku="EL-108420",
                name="NOIKLX 5G2,5 mm² installationskabel (100 m)",
                category="El — Kabler",
                unit="RL",
                list_price_dkk=Decimal("1680.00"),
                discount_pct=Decimal("48.0"),
                net_price_dkk=Decimal("873.60"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1320,
            ),
            AgreementItem(
                sku="EL-204115",
                name="LK FUGA stikkontakt 1,5M m/jord hvid",
                category="El — Installationsmateriel",
                unit="STK",
                list_price_dkk=Decimal("165.00"),
                discount_pct=Decimal("42.0"),
                net_price_dkk=Decimal("95.70"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1320,
            ),
            AgreementItem(
                sku="EL-305900",
                name="Schneider Acti9 iC60N 16A C 3P+N automatsikring",
                category="El — Tavlekomponenter",
                unit="STK",
                list_price_dkk=Decimal("640.00"),
                discount_pct=Decimal("45.0"),
                net_price_dkk=Decimal("352.00"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1320,
            ),
            AgreementItem(
                sku="EL-512040",
                name="SG Armaturen Junistar Soft LED 2700K mat hvid",
                category="El — Belysning",
                unit="STK",
                list_price_dkk=Decimal("490.00"),
                discount_pct=Decimal("35.0"),
                net_price_dkk=Decimal("318.50"),
                expected_vat_pct=Decimal("25.0"),
                economic_account=1320,
            ),
        ],
    )


SAMPLE_OIOUBL_OVERCHARGE = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:UBLVersionID>2.0</cbc:UBLVersionID>
  <cbc:CustomizationID>OIOUBL-2.02</cbc:CustomizationID>
  <cbc:ProfileID>Procurement-BilSim-1.0</cbc:ProfileID>
  <cbc:ID>FAK-2027-4812</cbc:ID>
  <cbc:IssueDate>2027-01-04</cbc:IssueDate>
  <cbc:DueDate>2027-02-03</cbc:DueDate>
  <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
  <cac:OrderReference>
    <cbc:ID>SAG-2027-104</cbc:ID>
  </cac:OrderReference>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cbc:EndpointID schemeID="DK:CVR">DK10000011</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID schemeID="DK:CVR">DK10000011</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>
    <cac:Party>
      <cbc:EndpointID schemeID="DK:CVR">DK10000099</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID schemeID="DK:CVR">DK10000099</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingCustomerParty>
  <cac:AllowanceCharge>
    <cbc:ChargeIndicator>true</cbc:ChargeIndicator>
    <cbc:AllowanceChargeReason>Miljø- og ekspeditionsgebyr (uaftalt tillæg)</cbc:AllowanceChargeReason>
    <cbc:Amount currencyID="DKK">145.00</cbc:Amount>
    <cac:TaxCategory>
      <cbc:ID>S</cbc:ID>
      <cbc:Percent>25</cbc:Percent>
    </cac:TaxCategory>
  </cac:AllowanceCharge>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="DKK">2975.00</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="DKK">11900.00</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="DKK">2975.00</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="DKK">11755.00</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="DKK">11900.00</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="DKK">14875.00</cbc:TaxInclusiveAmount>
    <cbc:ChargeTotalAmount currencyID="DKK">145.00</cbc:ChargeTotalAmount>
    <cbc:PayableAmount currencyID="DKK">14875.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="RL">4</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">3100.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Uponor PEX-a rør i rør 15 mm (50 m rulle)</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-402190</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">775.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>2</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">20</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1140.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Viega Profipress kobberbøjning 22 mm 90°</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-118450</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">57.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>3</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">2</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">4380.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Grundfos Alpha2 25-40 180 cirkulationspumpe</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-773100</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">2190.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>4</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">10</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1705.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Danfoss RA-N 15 radiatorventil vinkelløb</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-309210</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">170.50</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>5</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">10</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1430.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Danfoss Aveo termostatføler RA-klik</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-309225</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">143.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
</Invoice>
"""


SAMPLE_PEPPOL_VAT_MISMATCH = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ProfileID>urn:fdc:peppol.eu:2017:poacc:billing:01:1.0</cbc:ProfileID>
  <cbc:ID>EL-2027-9044</cbc:ID>
  <cbc:IssueDate>2027-01-05</cbc:IssueDate>
  <cbc:DueDate>2027-02-04</cbc:DueDate>
  <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
  <cac:OrderReference>
    <cbc:ID>SAG-2027-208</cbc:ID>
  </cac:OrderReference>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cbc:EndpointID schemeID="0184">DK10000022</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Dansk El-Grossist Nord A/S (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Dansk El-Grossist Nord A/S (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID>DK10000022</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>
    <cac:Party>
      <cbc:EndpointID schemeID="0184">DK10000099</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID>DK10000099</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingCustomerParty>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="DKK">1287.70</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="DKK">5150.80</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="DKK">1287.70</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="DKK">1408.00</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="DKK">0.00</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>Z</cbc:ID>
        <cbc:Percent>0</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="DKK">6558.80</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="DKK">6558.80</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="DKK">7846.50</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="DKK">7846.50</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="RL">3</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">2620.80</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>NOIKLX 5G2,5 mm² installationskabel (100 m)</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>EL-108420</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">873.60</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>2</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">15</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1680.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>LK FUGA stikkontakt 1,5M m/jord hvid</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>EL-204115</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">112.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>3</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">4</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1408.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Schneider Acti9 iC60N 16A C 3P+N automatsikring</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>EL-305900</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>Z</cbc:ID>
        <cbc:Percent>0</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">352.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>4</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">2</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">850.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Special-kabelbakke varmgalvaniseret 100 mm (skaffevarer)</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>EL-999999</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">425.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
</Invoice>
"""


SAMPLE_OIOUBL_CLEAN = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:UBLVersionID>2.0</cbc:UBLVersionID>
  <cbc:CustomizationID>OIOUBL-2.02</cbc:CustomizationID>
  <cbc:ProfileID>Procurement-BilSim-1.0</cbc:ProfileID>
  <cbc:ID>FAK-2027-4890</cbc:ID>
  <cbc:IssueDate>2027-01-06</cbc:IssueDate>
  <cbc:DueDate>2027-02-05</cbc:DueDate>
  <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
  <cac:OrderReference>
    <cbc:ID>SAG-2027-119</cbc:ID>
  </cac:OrderReference>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cbc:EndpointID schemeID="DK:CVR">DK10000011</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID schemeID="DK:CVR">DK10000011</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>
    <cac:Party>
      <cbc:EndpointID schemeID="DK:CVR">DK10000099</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Fjordens VVS &amp; Klimateknik ApS (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID schemeID="DK:CVR">DK10000099</cbc:CompanyID>
      </cac:PartyLegalEntity>
    </cac:Party>
  </cac:AccountingCustomerParty>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="DKK">912.75</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="DKK">3651.00</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="DKK">912.75</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="DKK">3651.00</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="DKK">3651.00</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="DKK">4563.75</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="DKK">4563.75</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:InvoiceLine>
    <cbc:ID>1</cbc:ID>
    <cbc:InvoicedQuantity unitCode="RL">2</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1200.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Uponor PEX-a rør i rør 15 mm (50 m rulle)</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-402190</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">600.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>2</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">10</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">570.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Viega Profipress kobberbøjning 22 mm 90°</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-118450</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">57.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>3</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">6</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1023.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Danfoss RA-N 15 radiatorventil vinkelløb</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-309210</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">170.50</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
  <cac:InvoiceLine>
    <cbc:ID>4</cbc:ID>
    <cbc:InvoicedQuantity unitCode="STK">6</cbc:InvoicedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">858.00</cbc:LineExtensionAmount>
    <cac:Item>
      <cbc:Name>Danfoss Aveo termostatføler RA-klik</cbc:Name>
      <cac:SellersItemIdentification>
        <cbc:ID>VVS-309225</cbc:ID>
      </cac:SellersItemIdentification>
      <cac:ClassifiedTaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:ClassifiedTaxCategory>
    </cac:Item>
    <cac:Price>
      <cbc:PriceAmount currencyID="DKK">143.00</cbc:PriceAmount>
    </cac:Price>
  </cac:InvoiceLine>
</Invoice>
"""


SAMPLE_INVOICES = [
    {
        "id": "oioubl-vvs-overcharge",
        "label": "VVS-faktura m. overfakturering & gebyr (OIOUBL 2.02)",
        "badge": "Afvigelse",
        "description": "5 varelinjer fra fiktiv VVS-grossist: 2 linjer faktureret over rabataftalen + 145 kr. uaftalt miljøgebyr.",
        "xml": SAMPLE_OIOUBL_OVERCHARGE,
    },
    {
        "id": "peppol-el-vat-mismatch",
        "label": "El-faktura m. momsafvigelse & ukendt vare (Peppol 3.0)",
        "badge": "Momsfejl",
        "description": "4 varelinjer fra fiktiv el-grossist: forkert 0 % moms på dansk varelinje, mindre prisafvigelse og ukendt skaffevarer-SKU.",
        "xml": SAMPLE_PEPPOL_VAT_MISMATCH,
    },
    {
        "id": "oioubl-clean-approved",
        "label": "Godkendt VVS-faktura — 0 afvigelser (OIOUBL 2.02)",
        "badge": "Godkendt",
        "description": "4 varelinjer der matcher rabataftalen 100 % — klar til automatisk e-conomic leverandørkladde.",
        "xml": SAMPLE_OIOUBL_CLEAN,
    },
]
