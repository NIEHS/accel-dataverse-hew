import unittest

from accelerator_dataverse_hew.crosswalks.amadeus import product_geography_to_hew
from accelerator_dataverse_hew.crosswalks.discovery import discovery_values
from accelerator_dataverse_hew.crosswalks.publication.v1 import (
    CrosswalkContext,
    crosswalk_publication,
)


class AmadeusGeographyTest(unittest.TestCase):
    def test_known_descriptors_project_to_hew_discovery_and_coverage(self):
        for descriptor, region, label in (
            (" Contiguous United States ", "united_states", "United States"),
            ("GLOBAL", "global_or_unspecified_location", "Global or unspecified location"),
        ):
            with self.subTest(descriptor=descriptor):
                hew = product_geography_to_hew({"spatial_extent_descriptor": descriptor})
                self.assertEqual(hew["spatial_coverage"], descriptor)
                self.assertEqual(hew["geographic_locations"], [region])
                fields, _ = discovery_values(hew)
                self.assertEqual(fields["hewGeographyConcept"], [label])
                self.assertNotIn("hewGeographyAlias", fields)
                self.assertNotIn("hewGeographyExactMapping", fields)
                # Exercise the existing HEW metadata projection independently of
                # the unsupported full Amadeus dataset crosswalk.
                record = {"id": "HEWRES:test", "title": "Test", "resource_type": "literature", **hew}
                ctx = CrosswalkContext(catalog_version="test", metadata_block_version="test", target_collection="test")
                blocks = crosswalk_publication(record, ctx).to_dataverse_payload()["datasetVersion"]["metadataBlocks"]
                spatial = {f["typeName"]: f["value"] for f in blocks["geospatial"]["fields"]}
                self.assertEqual(spatial["geographicCoverage"][0]["otherGeographicCoverage"]["value"], descriptor.strip())

    def test_ambiguous_or_missing_coverage_does_not_infer_location(self):
        for descriptor in ("North America", "United States and territories", "North America, Hawaii and Puerto Rico", "unknown"):
            self.assertEqual(product_geography_to_hew({"spatial_extent_descriptor": descriptor}), {"spatial_coverage": descriptor})
        self.assertEqual(product_geography_to_hew({"spatial_extent_bbox_wkt": "POLYGON EMPTY"}), {})
        self.assertEqual(product_geography_to_hew({"spatial_extent_descriptor": "  "}), {})


if __name__ == "__main__":
    unittest.main()
