package com.knel.tax.mefemit;

import static org.junit.jupiter.api.Assertions.*;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

/**
 * IRS-GATED tests (tag "irs-gated"): excluded from the default build
 * (surefire groupsExcluded), enabled via -Dgroups=irs-gated.
 *
 * These FAIL LOUDLY (fail-closed) until real IRS SOR schema packages are
 * vendored under src/main/xsd/<form-year>/ with checksums. They exist so the
 * moment packages land, this build proves codegen + validation end-to-end —
 * and so nobody can mistake a green default build for "MeF capable".
 * Provenance law: third-party XSD mirrors are rejected (README).
 */
@Tag("irs-gated")
class IrsSchemaGateTest {

  private static final String XSD_ROOT = "src/main/xsd";

  @Test
  @DisplayName("GATE: vendored IRS XSD packages exist with checksums (fails until SOR delivery)")
  void irsXsdPackagesVendored() {
    Path root = Path.of(XSD_ROOT);
    assertTrue(Files.isDirectory(root),
        "IRS MeF schemas are SOR-gated (not public). Vendor the e-Services SOR "
            + "package under " + XSD_ROOT + "/<form-year>/ with checksums first. "
            + "See mef-emit/README.md. Founder action: e-file application with "
            + "software-developer provider option (fork F1).");
    try (var years = Files.list(root)) {
      long yearDirs = years.filter(Files::isDirectory).count();
      assertTrue(yearDirs > 0, "no form-year directories under " + XSD_ROOT + "/");
      try (var dirs = Files.list(root)) {
        dirs.filter(Files::isDirectory).forEach(yearDir -> {
          boolean hasXsd = false;
          boolean hasChecksum = false;
          try (var s = Files.walk(yearDir)) {
            hasXsd = s.anyMatch(p -> p.toString().endsWith(".xsd"));
          } catch (Exception e) {
            fail("walk failed for " + yearDir + ": " + e.getMessage());
          }
          try (var s = Files.list(yearDir)) {
            hasChecksum = s.anyMatch(p -> {
              String n = p.getFileName().toString().toLowerCase();
              return n.endsWith(".sha256") || n.endsWith(".sha512") || n.contains("checksum");
            });
          } catch (Exception e) {
            fail("checksum scan failed for " + yearDir + ": " + e.getMessage());
          }
          assertTrue(hasXsd, yearDir + ": no .xsd files");
          assertTrue(hasChecksum, yearDir + ": no checksum file — provenance required");
        });
      } catch (Exception e) {
        fail("list failed for " + root + ": " + e.getMessage());
      }
    } catch (Exception e) {
      fail("list failed for " + root + ": " + e.getMessage());
    }
  }
}
