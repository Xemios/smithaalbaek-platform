from __future__ import annotations

from .db import (
    DEFAULT_AGREEMENT_ID,
    FRENCH_AGREEMENT_ID,
    fetch_agreement,
    fetch_all_agreements,
)
from .models import DiscountAgreement


def get_default_agreement() -> DiscountAgreement:
    """100% syntetisk dansk VVS/El-grossist rabataftale til demoformål (fra read-only SQLite)."""
    return fetch_agreement(DEFAULT_AGREEMENT_ID)


def get_french_agreement() -> DiscountAgreement:
    """100% syntetisk fransk Factur-X B2B-rabataftale i EUR med 20 % TVA (fra read-only SQLite)."""
    return fetch_agreement(FRENCH_AGREEMENT_ID)


def get_agreement_map() -> dict[str, DiscountAgreement]:
    """Returner alle seedede rabataftaler indekseret på agreement_id."""
    return fetch_all_agreements()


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
      <cbc:Name>Special-kabelbakke varmgalvaniseret 100 mm (skaffevare)</cbc:Name>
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


SAMPLE_PEPPOL_CREDIT_NOTE = """<?xml version="1.0" encoding="UTF-8"?>
<CreditNote xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
            xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
            xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ProfileID>urn:fdc:peppol.eu:2017:poacc:billing:01:1.0</cbc:ProfileID>
  <cbc:ID>KRN-2027-0194</cbc:ID>
  <cbc:IssueDate>2027-01-08</cbc:IssueDate>
  <cbc:DocumentCurrencyCode>DKK</cbc:DocumentCurrencyCode>
  <cac:OrderReference>
    <cbc:ID>SAG-2027-104</cbc:ID>
  </cac:OrderReference>
  <cac:BillingReference>
    <cac:InvoiceDocumentReference>
      <cbc:ID>FAK-2027-4812</cbc:ID>
    </cac:InvoiceDocumentReference>
  </cac:BillingReference>
  <cac:AccountingSupplierParty>
    <cac:Party>
      <cbc:EndpointID schemeID="0184">DK10000011</cbc:EndpointID>
      <cac:PartyName>
        <cbc:Name>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:Name>
      </cac:PartyName>
      <cac:PartyLegalEntity>
        <cbc:RegistrationName>Nordjysk VVS-Engros A/S (Fiktiv)</cbc:RegistrationName>
        <cbc:CompanyID>DK10000011</cbc:CompanyID>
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
    <cbc:TaxAmount currencyID="DKK">300.00</cbc:TaxAmount>
    <cac:TaxSubtotal>
      <cbc:TaxableAmount currencyID="DKK">1200.00</cbc:TaxableAmount>
      <cbc:TaxAmount currencyID="DKK">300.00</cbc:TaxAmount>
      <cac:TaxCategory>
        <cbc:ID>S</cbc:ID>
        <cbc:Percent>25</cbc:Percent>
      </cac:TaxCategory>
    </cac:TaxSubtotal>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:LineExtensionAmount currencyID="DKK">1200.00</cbc:LineExtensionAmount>
    <cbc:TaxExclusiveAmount currencyID="DKK">1200.00</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="DKK">1500.00</cbc:TaxInclusiveAmount>
    <cbc:PayableAmount currencyID="DKK">1500.00</cbc:PayableAmount>
  </cac:LegalMonetaryTotal>
  <cac:CreditNoteLine>
    <cbc:ID>1</cbc:ID>
    <cbc:CreditedQuantity unitCode="RL">2</cbc:CreditedQuantity>
    <cbc:LineExtensionAmount currencyID="DKK">1200.00</cbc:LineExtensionAmount>
    <cac:AllowanceCharge>
      <cbc:ChargeIndicator>false</cbc:ChargeIndicator>
      <cbc:AllowanceChargeReason>Aftalt grossistrabat 52 %</cbc:AllowanceChargeReason>
      <cbc:Amount currencyID="DKK">1300.00</cbc:Amount>
    </cac:AllowanceCharge>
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
      <cbc:PriceAmount currencyID="DKK">1250.00</cbc:PriceAmount>
    </cac:Price>
  </cac:CreditNoteLine>
</CreditNote>
"""


SAMPLE_FACTURX_FR = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
                          xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
                          xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"
                          xmlns:qdt="urn:un:unece:uncefact:data:standard:QualifiedDataType:100">
  <rsm:ExchangedDocumentContext>
    <ram:BusinessProcessSpecifiedDocumentContextParameter>
      <ram:ID>A1</ram:ID>
    </ram:BusinessProcessSpecifiedDocumentContextParameter>
    <ram:GuidelineSpecifiedDocumentContextParameter>
      <ram:ID>urn:cen.eu:en16931:2017#compliant#urn:factur-x.eu:1p0:en16931</ram:ID>
    </ram:GuidelineSpecifiedDocumentContextParameter>
  </rsm:ExchangedDocumentContext>
  <rsm:ExchangedDocument>
    <ram:ID>FX-2027-0842</ram:ID>
    <ram:TypeCode>380</ram:TypeCode>
    <ram:IssueDateTime>
      <udt:DateTimeString format="102">20270109</udt:DateTimeString>
    </ram:IssueDateTime>
  </rsm:ExchangedDocument>
  <rsm:SupplyChainTradeTransaction>
    <ram:IncludedSupplyChainTradeLineItem>
      <ram:AssociatedDocumentLineDocument>
        <ram:LineID>1</ram:LineID>
      </ram:AssociatedDocumentLineDocument>
      <ram:SpecifiedTradeProduct>
        <ram:SellerAssignedID>FR-CVC-4021</ram:SellerAssignedID>
        <ram:Name>Tube PER multicouche isolé Ø16 mm (couronne 100 m)</ram:Name>
      </ram:SpecifiedTradeProduct>
      <ram:SpecifiedLineTradeAgreement>
        <ram:NetPriceProductTradePrice>
          <ram:ChargeAmount>119.00</ram:ChargeAmount>
        </ram:NetPriceProductTradePrice>
      </ram:SpecifiedLineTradeAgreement>
      <ram:SpecifiedLineTradeDelivery>
        <ram:BilledQuantity unitCode="C62">5</ram:BilledQuantity>
      </ram:SpecifiedLineTradeDelivery>
      <ram:SpecifiedLineTradeSettlement>
        <ram:ApplicableTradeTax>
          <ram:TypeCode>VAT</ram:TypeCode>
          <ram:CategoryCode>S</ram:CategoryCode>
          <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
        </ram:ApplicableTradeTax>
        <ram:SpecifiedTradeSettlementLineMonetarySummation>
          <ram:LineTotalAmount>595.00</ram:LineTotalAmount>
        </ram:SpecifiedTradeSettlementLineMonetarySummation>
      </ram:SpecifiedLineTradeSettlement>
    </ram:IncludedSupplyChainTradeLineItem>
    <ram:IncludedSupplyChainTradeLineItem>
      <ram:AssociatedDocumentLineDocument>
        <ram:LineID>2</ram:LineID>
      </ram:AssociatedDocumentLineDocument>
      <ram:SpecifiedTradeProduct>
        <ram:SellerAssignedID>FR-CVC-7730</ram:SellerAssignedID>
        <ram:Name>Circulateur chauffage classe A 25-40 180 mm</ram:Name>
      </ram:SpecifiedTradeProduct>
      <ram:SpecifiedLineTradeAgreement>
        <ram:NetPriceProductTradePrice>
          <ram:ChargeAmount>390.00</ram:ChargeAmount>
        </ram:NetPriceProductTradePrice>
      </ram:SpecifiedLineTradeAgreement>
      <ram:SpecifiedLineTradeDelivery>
        <ram:BilledQuantity unitCode="C62">3</ram:BilledQuantity>
      </ram:SpecifiedLineTradeDelivery>
      <ram:SpecifiedLineTradeSettlement>
        <ram:ApplicableTradeTax>
          <ram:TypeCode>VAT</ram:TypeCode>
          <ram:CategoryCode>S</ram:CategoryCode>
          <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
        </ram:ApplicableTradeTax>
        <ram:SpecifiedTradeAllowanceCharge>
          <ram:ChargeIndicator>
            <udt:Indicator>false</udt:Indicator>
          </ram:ChargeIndicator>
          <ram:ActualAmount>175.50</ram:ActualAmount>
          <ram:Reason>Remise commerciale partielle 15 % (au lieu de 35 % contractuels)</ram:Reason>
        </ram:SpecifiedTradeAllowanceCharge>
        <ram:SpecifiedTradeSettlementLineMonetarySummation>
          <ram:LineTotalAmount>994.50</ram:LineTotalAmount>
        </ram:SpecifiedTradeSettlementLineMonetarySummation>
      </ram:SpecifiedLineTradeSettlement>
    </ram:IncludedSupplyChainTradeLineItem>
    <ram:IncludedSupplyChainTradeLineItem>
      <ram:AssociatedDocumentLineDocument>
        <ram:LineID>3</ram:LineID>
      </ram:AssociatedDocumentLineDocument>
      <ram:SpecifiedTradeProduct>
        <ram:SellerAssignedID>FR-ELE-3059</ram:SellerAssignedID>
        <ram:Name>Disjoncteur tétrapolaire 16A courbe C 4,5/6 kA</ram:Name>
      </ram:SpecifiedTradeProduct>
      <ram:SpecifiedLineTradeAgreement>
        <ram:NetPriceProductTradePrice>
          <ram:ChargeAmount>51.00</ram:ChargeAmount>
        </ram:NetPriceProductTradePrice>
      </ram:SpecifiedLineTradeAgreement>
      <ram:SpecifiedLineTradeDelivery>
        <ram:BilledQuantity unitCode="C62">10</ram:BilledQuantity>
      </ram:SpecifiedLineTradeDelivery>
      <ram:SpecifiedLineTradeSettlement>
        <ram:ApplicableTradeTax>
          <ram:TypeCode>VAT</ram:TypeCode>
          <ram:CategoryCode>S</ram:CategoryCode>
          <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
        </ram:ApplicableTradeTax>
        <ram:SpecifiedTradeSettlementLineMonetarySummation>
          <ram:LineTotalAmount>510.00</ram:LineTotalAmount>
        </ram:SpecifiedTradeSettlementLineMonetarySummation>
      </ram:SpecifiedLineTradeSettlement>
    </ram:IncludedSupplyChainTradeLineItem>
    <ram:IncludedSupplyChainTradeLineItem>
      <ram:AssociatedDocumentLineDocument>
        <ram:LineID>4</ram:LineID>
      </ram:AssociatedDocumentLineDocument>
      <ram:SpecifiedTradeProduct>
        <ram:SellerAssignedID>FR-CVC-1184</ram:SellerAssignedID>
        <ram:Name>Raccord à sertir laiton Ø22 mm coude 90° (lot de 10)</ram:Name>
      </ram:SpecifiedTradeProduct>
      <ram:SpecifiedLineTradeAgreement>
        <ram:NetPriceProductTradePrice>
          <ram:ChargeAmount>29.40</ram:ChargeAmount>
        </ram:NetPriceProductTradePrice>
      </ram:SpecifiedLineTradeAgreement>
      <ram:SpecifiedLineTradeDelivery>
        <ram:BilledQuantity unitCode="C62">10</ram:BilledQuantity>
      </ram:SpecifiedLineTradeDelivery>
      <ram:SpecifiedLineTradeSettlement>
        <ram:ApplicableTradeTax>
          <ram:TypeCode>VAT</ram:TypeCode>
          <ram:CategoryCode>S</ram:CategoryCode>
          <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
        </ram:ApplicableTradeTax>
        <ram:SpecifiedTradeSettlementLineMonetarySummation>
          <ram:LineTotalAmount>294.00</ram:LineTotalAmount>
        </ram:SpecifiedTradeSettlementLineMonetarySummation>
      </ram:SpecifiedLineTradeSettlement>
    </ram:IncludedSupplyChainTradeLineItem>
    <ram:ApplicableHeaderTradeAgreement>
      <ram:BuyerReference>CMD-FR-2027-318</ram:BuyerReference>
      <ram:SellerTradeParty>
        <ram:Name>Hexagone Génie Climatique SAS (Fictif)</ram:Name>
        <ram:SpecifiedLegalOrganization>
          <ram:ID schemeID="0002">900000112</ram:ID>
        </ram:SpecifiedLegalOrganization>
        <ram:SpecifiedTaxRegistration>
          <ram:ID schemeID="VA">FR12900000112</ram:ID>
        </ram:SpecifiedTaxRegistration>
      </ram:SellerTradeParty>
      <ram:BuyerTradeParty>
        <ram:Name>Ateliers Thermiques de Lyon SARL (Fictif)</ram:Name>
        <ram:SpecifiedLegalOrganization>
          <ram:ID schemeID="0002">900000889</ram:ID>
        </ram:SpecifiedLegalOrganization>
        <ram:SpecifiedTaxRegistration>
          <ram:ID schemeID="VA">FR88900000889</ram:ID>
        </ram:SpecifiedTaxRegistration>
      </ram:BuyerTradeParty>
      <ram:BuyerOrderReferencedDocument>
        <ram:IssuerAssignedID>CMD-FR-2027-318</ram:IssuerAssignedID>
      </ram:BuyerOrderReferencedDocument>
    </ram:ApplicableHeaderTradeAgreement>
    <ram:ApplicableHeaderTradeDelivery/>
    <ram:ApplicableHeaderTradeSettlement>
      <ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode>
      <ram:ApplicableTradeTax>
        <ram:CalculatedAmount>487.70</ram:CalculatedAmount>
        <ram:TypeCode>VAT</ram:TypeCode>
        <ram:BasisAmount>2438.50</ram:BasisAmount>
        <ram:CategoryCode>S</ram:CategoryCode>
        <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
      </ram:ApplicableTradeTax>
      <ram:SpecifiedTradeAllowanceCharge>
        <ram:ChargeIndicator>
          <udt:Indicator>true</udt:Indicator>
        </ram:ChargeIndicator>
        <ram:ActualAmount>45.00</ram:ActualAmount>
        <ram:Reason>Frais de dossier Plateforme Agréée &amp; éco-contribution (non contractuels)</ram:Reason>
        <ram:CategoryTradeTax>
          <ram:TypeCode>VAT</ram:TypeCode>
          <ram:CategoryCode>S</ram:CategoryCode>
          <ram:RateApplicablePercent>20.00</ram:RateApplicablePercent>
        </ram:CategoryTradeTax>
      </ram:SpecifiedTradeAllowanceCharge>
      <ram:SpecifiedTradePaymentTerms>
        <ram:DueDateDateTime>
          <udt:DateTimeString format="102">20270208</udt:DateTimeString>
        </ram:DueDateDateTime>
      </ram:SpecifiedTradePaymentTerms>
      <ram:SpecifiedTradeSettlementHeaderMonetarySummation>
        <ram:LineTotalAmount>2393.50</ram:LineTotalAmount>
        <ram:ChargeTotalAmount>45.00</ram:ChargeTotalAmount>
        <ram:AllowanceTotalAmount>0.00</ram:AllowanceTotalAmount>
        <ram:TaxBasisTotalAmount>2438.50</ram:TaxBasisTotalAmount>
        <ram:TaxTotalAmount currencyID="EUR">487.70</ram:TaxTotalAmount>
        <ram:GrandTotalAmount>2926.20</ram:GrandTotalAmount>
        <ram:DuePayableAmount>2926.20</ram:DuePayableAmount>
      </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
    </ram:ApplicableHeaderTradeSettlement>
  </rsm:SupplyChainTradeTransaction>
</rsm:CrossIndustryInvoice>
"""


SAMPLE_INVOICES = [
    {
        "id": "oioubl-vvs-overcharge",
        "agreement_id": DEFAULT_AGREEMENT_ID,
        "label": "VVS-faktura m. overfakturering & gebyr (OIOUBL 2.02)",
        "label_en": "Plumbing invoice w/ overbilling & unagreed fee (OIOUBL 2.02)",
        "label_fr": "Facture CVC — surfacturation & frais (OIOUBL 2.02)",
        "badge": "Afvigelse",
        "badge_en": "Discrepancy",
        "badge_fr": "Écart détecté",
        "description": "5 varelinjer fra fiktiv VVS-grossist: 2 linjer faktureret over rabataftalen + 145 kr. uaftalt miljøgebyr.",
        "description_en": "5 lines from synthetic plumbing wholesaler: 2 lines billed above discount agreement + 145 DKK unagreed environmental fee.",
        "description_fr": "5 lignes d'un grossiste CVC danois fictif : 2 lignes surfacturées + 145 DKK de frais non contractuels.",
        "xml": SAMPLE_OIOUBL_OVERCHARGE,
    },
    {
        "id": "peppol-el-vat-mismatch",
        "agreement_id": DEFAULT_AGREEMENT_ID,
        "label": "El-faktura m. momsafvigelse & ukendt vare (Peppol 3.0)",
        "label_en": "Electrical invoice w/ VAT mismatch & unknown SKU (Peppol 3.0)",
        "label_fr": "Facture électrique — erreur TVA & réf. inconnue (Peppol 3.0)",
        "badge": "Momsfejl",
        "badge_en": "VAT Error",
        "badge_fr": "Erreur TVA",
        "description": "4 varelinjer fra fiktiv el-grossist: forkert 0 % moms på dansk varelinje, prisafvigelse og ukendt skaffevare-SKU.",
        "description_en": "4 lines from synthetic electrical wholesaler: wrong 0% VAT on Danish line, price overcharge, and unknown special-order SKU.",
        "description_fr": "4 lignes d'un grossiste électrique fictif : TVA erronée à 0 %, écart de prix et référence hors contrat.",
        "xml": SAMPLE_PEPPOL_VAT_MISMATCH,
    },
    {
        "id": "oioubl-clean-approved",
        "agreement_id": DEFAULT_AGREEMENT_ID,
        "label": "Godkendt VVS-faktura — 0 afvigelser (OIOUBL 2.02)",
        "label_en": "Approved invoice — 0 discrepancies (OIOUBL 2.02)",
        "label_fr": "Facture conforme — 0 écart (OIOUBL 2.02)",
        "badge": "Godkendt",
        "badge_en": "Approved",
        "badge_fr": "Conforme",
        "description": "4 varelinjer der matcher rabataftalen 100 % — klar til automatisk e-conomic leverandørkladde.",
        "description_en": "4 lines matching net agreement prices & 25% VAT 100% — ready for automated e-conomic supplier draft.",
        "description_fr": "4 lignes 100 % conformes au contrat-cadre et à la TVA 25 % — prêtes pour l'export comptable.",
        "xml": SAMPLE_OIOUBL_CLEAN,
    },
    {
        "id": "peppol-creditnote-allowance",
        "agreement_id": DEFAULT_AGREEMENT_ID,
        "label": "Kreditnota m. linjerabat — Peppol BIS 3.0 <CreditNote>",
        "label_en": "Credit note w/ line allowance — Peppol BIS 3.0 <CreditNote>",
        "label_fr": "Avoir avec remise ligne — Peppol BIS 3.0 <CreditNote>",
        "badge": "Godkendt",
        "badge_en": "Approved",
        "badge_fr": "Conforme",
        "description": "Peppol <CreditNote> (ref. FAK-2027-4812) med listepris + linjeniveau AllowanceCharge (52 % rabat) og afbalanceret modpostering.",
        "description_en": "Peppol <CreditNote> (ref. FAK-2027-4812) using list price + line-level AllowanceCharge (52% discount) and balanced credit reversal.",
        "description_fr": "Avoir Peppol (réf. FAK-2027-4812) avec remise ligne AllowanceCharge (52 %) et écriture inversée équilibrée.",
        "xml": SAMPLE_PEPPOL_CREDIT_NOTE,
    },
    {
        "id": "facturx-fr-pa-audit",
        "agreement_id": FRENCH_AGREEMENT_ID,
        "label": "Fransk Factur-X CII (20 % TVA, EUR) — overfakturering & gebyr",
        "label_en": "French Factur-X CII (20% TVA, EUR) — overcharge & PA fee",
        "label_fr": "Factur-X CII France (TVA 20 %, EUR) — écart prix, remise & frais PA",
        "badge": "Factur-X",
        "badge_en": "Factur-X",
        "badge_fr": "Factur-X · Écart",
        "description": "4 varelinjer i UN/CEFACT CII (EN 16931, EUR, 20 % fransk TVA): overpris, manglende aftalt rabat (15 % vs. 35 %) + 45 EUR uaftalt PA-gebyr.",
        "description_en": "4 lines in UN/CEFACT CII (EN 16931, EUR, 20% French TVA): unit-price overcharge, missing contract discount (15% vs 35%), and 45 EUR unagreed PA fee.",
        "description_fr": "4 lignes Factur-X CII (EN 16931, EUR, TVA 20 %) : surfacturation unitaire, remise contractuelle partielle (15 % vs 35 %) + 45 € de frais Plateforme Agréée non contractuels.",
        "xml": SAMPLE_FACTURX_FR,
    },
]
