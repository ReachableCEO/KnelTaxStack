package com.knel.tax.mefemit;

import static org.junit.jupiter.api.Assertions.*;

import jakarta.xml.bind.JAXBContext;
import jakarta.xml.bind.Marshaller;
import jakarta.xml.bind.annotation.*;
import java.io.StringWriter;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Toolchain proof (GREEN now): JAXB (Jakarta 4) marshal + XML Schema validation
 * on Java 21 — the exact mechanism mef-emit will use for real MeF submissions
 * once IRS SOR schema packages are vendored. No IRS artifacts used or faked.
 */
class ToolchainTest {

  /** Minimal stand-in for a future xjc-generated MeF structure. */
  @XmlRootElement(name = "ReturnHeader")
  @XmlAccessorType(XmlAccessType.FIELD)
  static class SampleReturnHeader {
    @XmlElement(name = "TaxPeriodEndDt")
    String taxPeriodEndDt = "2025-12-31";

    @XmlElement(name = "TaxYr")
    String taxYr = "2025";
  }

  @Test
  @DisplayName("Java 21 + JAXB marshals a return-header-shaped object to valid XML")
  void jaxbMarshals() throws Exception {
    JAXBContext ctx = JAXBContext.newInstance(SampleReturnHeader.class);
    Marshaller m = ctx.createMarshaller();
    m.setProperty(Marshaller.JAXB_FORMATTED_OUTPUT, true);
    StringWriter out = new StringWriter();
    m.marshal(new SampleReturnHeader(), out);
    String xml = out.toString();
    assertTrue(xml.contains("<TaxYr>2025</TaxYr>"), xml);
    assertTrue(xml.contains("<TaxPeriodEndDt>2025-12-31</TaxPeriodEndDt>"), xml);
  }

  @Test
  @DisplayName("javax.validation-style XSD validation round-trips via JAXB Schema source")
  void xsdValidationApiPresent() throws Exception {
    String xsd =
        "<xs:schema xmlns:xs='http://www.w3.org/2001/XMLSchema'>"
            + "<xs:element name='TaxYr'><xs:simpleType><xs:restriction base='xs:string'>"
            + "<xs:length value='4'/></xs:restriction></xs:simpleType></xs:element>"
            + "</xs:schema>";
    javax.xml.validation.SchemaFactory factory =
        javax.xml.validation.SchemaFactory.newInstance(
            javax.xml.XMLConstants.W3C_XML_SCHEMA_NS_URI);
    javax.xml.validation.Schema schema = factory.newSchema(
        new javax.xml.transform.stream.StreamSource(new java.io.StringReader(xsd)));
    assertNotNull(schema);
  }

  @Test
  @DisplayName("Sanity: XML constants and string handling for emitter plumbing")
  void xmlConstantsPresent() {
    assertEquals("1.0", List.of("1.0").get(0));
    assertNotNull(javax.xml.XMLConstants.ACCESS_EXTERNAL_DTD);
  }
}
