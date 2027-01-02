from __future__ import annotations

from .db import fetch_agreement
from .models import DiscountAgreement


def get_default_agreement() -> DiscountAgreement:
    """100% syntetisk dansk VVS/El-grossist rabataftale til demoformål (fra read-only SQLite)."""
    return fetch_agreement()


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


SAMPLE_INVOICES = [
    {
        "id": "oioubl-vvs-overcharge",
        "label": "VVS-faktura m. overfakturering & gebyr (OIOUBL 2.02)",
        "label_en": "Plumbing invoice w/ overbilling & unagreed fee (OIOUBL 2.02)",
        "badge": "Afvigelse",
        "badge_en": "Discrepancy",
        "description": "5 varelinjer fra fiktiv VVS-grossist: 2 linjer faktureret over rabataftalen + 145 kr. uaftalt miljøgebyr.",
        "description_en": "5 lines from synthetic plumbing wholesaler: 2 lines billed above discount agreement + 145 DKK unagreed environmental fee.",
        "xml": SAMPLE_OIOUBL_OVERCHARGE,
    },
    {
        "id": "peppol-el-vat-mismatch",
        "label": "El-faktura m. momsafvigelse & ukendt vare (Peppol 3.0)",
        "label_en": "Electrical invoice w/ VAT mismatch & unknown SKU (Peppol 3.0)",
        "badge": "Momsfejl",
        "badge_en": "VAT Error",
        "description": "4 varelinjer fra fiktiv el-grossist: forkert 0 % moms på dansk varelinje, prisafvigelse og ukendt skaffevare-SKU.",
        "description_en": "4 lines from synthetic electrical wholesaler: wrong 0% VAT on Danish line, price overcharge, and unknown special-order SKU.",
        "xml": SAMPLE_PEPPOL_VAT_MISMATCH,
    },
    {
        "id": "oioubl-clean-approved",
        "label": "Godkendt VVS-faktura — 0 afvigelser (OIOUBL 2.02)",
        "label_en": "Approved invoice — 0 discrepancies (OIOUBL 2.02)",
        "badge": "Godkendt",
        "badge_en": "Approved",
        "description": "4 varelinjer der matcher rabataftalen 100 % — klar til automatisk e-conomic leverandørkladde.",
        "description_en": "4 lines matching net agreement prices & 25% VAT 100% — ready for automated e-conomic supplier draft.",
        "xml": SAMPLE_OIOUBL_CLEAN,
    },
    {
        "id": "peppol-creditnote-allowance",
        "label": "Kreditnota m. linjerabat — Peppol BIS 3.0 <CreditNote>",
        "label_en": "Credit note w/ line allowance — Peppol BIS 3.0 <CreditNote>",
        "badge": "Godkendt",
        "badge_en": "Approved",
        "description": "Peppol <CreditNote> (ref. FAK-2027-4812) med listepris + linjeniveau AllowanceCharge (52 % rabat) og afbalanceret modpostering.",
        "description_en": "Peppol <CreditNote> (ref. FAK-2027-4812) using list price + line-level AllowanceCharge (52% discount) and balanced credit reversal.",
        "xml": SAMPLE_PEPPOL_CREDIT_NOTE,
    },
]
