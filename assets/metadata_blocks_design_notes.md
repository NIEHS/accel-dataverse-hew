# Metadata Blocks Design Notes

## Authority and scope

The design follows HEW_Catalog_Data_Model schema 2.0.0 (hew-model/schema/hew.yaml and its modules),
and HEW_Measures vocabulary 1.0.0 (data/HewMeasures.yaml).
These are fresh block definitions; there are no legacy HEW aliases or migration fields.

The provisioning assets are cafe_custom.tsv and hew_custom.tsv. The loader
installs every custom block and enables them together with the installed
Dataverse citation and geospatial blocks. Empty optional blocks are not emitted
for individual records. The structured dataset fields and temporal-support
hierarchy are metadata-block version `hew-blocks-1.1.0`; existing Dataverse
installations must provision and verify the updated definitions before
submitting records that use them.

## CAFE first

cafe_custom.tsv provisions all four custom blocks exported in
accelerator-dataverse/cafe_blocks.json, including all fields and controlled values:

| Block | HEW content |
|---|---|
| AdditionalMetadataAboutDataset | Exact matches to the complete cafeDatasetTerms vocabulary |
| computationalworkflow | Workflow type, repository URL, documentation |
| customCAFEDataSources | Derivation indicator and structured source dataset provenance |
| customCAFEDataLocation | Geospatial-file indicator, CRS, file type, spatial resolution |

Use the installed field names and controlled values unchanged. Only map values
whose semantics match; a publication mentioning a dataset does not make the
publication a derived dataset. Set `cafeDerivedFromExistingDataset` to Yes only
when the catalog record documents derivation from identified source dataset(s).
Being model-produced does not by itself establish that lineage. The publication
crosswalk defaults both required CAFE indicators to No when the source provides
no evidence.

For geospatial resources, map coordinate_reference_system and
coordinate_reference_system_uri to cafeSpatialReferenceSystemName/URL;
map quantitative_spatial_resolution.resolution_value/unit to
cafeSpatialResolutionValue/Unit, using the Other fields when the unit is outside
the CAFE vocabulary. Do not duplicate those resource/file characteristics in a
HEW-only field. Variable support retains its own CRS and resolution within its
structured support value.

Use citation for title, subtitle, description/abstract, URL, identifiers
(including same_as), authors, contacts, contributors, funding, keywords,
publication details, language, and publication dates. Use dataset terms and access
configuration for license/access_rights, rather than inventing HEW text fields.

## Common discovery: hewDiscovery

All resource types share these facets:

| Meaning | Plain-text facet | Separate machine and synonym fields |
|---|---|---|
| Record type | hewResourceType | hewResourceTypeExactMapping |
| Exposure | hewExposureConcept | hewExposureCurie, hewExposureAlias, hewExposureExactMapping |
| Health impact | hewHealthImpactConcept | hewHealthImpactCurie, hewHealthImpactAlias, hewHealthImpactExactMapping |
| Geography | hewGeographyConcept | hewGeographyCurie, hewGeographyAlias, hewGeographyExactMapping |
| Topic/theme | hewTopicConcept | hewTopicCurie, hewTopicAlias, hewTopicExactMapping |
| Event type | hewEvent (free-text) | — |
| Data/tool | hewDataToolConcept | hewDataToolCurie, hewDataToolAlias, hewDataToolExactMapping |
| Model | — | hewModelExactMapping |

hewGeographicFeature is an additional plain-text facet. CURIEs, aliases, and
exact mapping fields are searchable but never facetable. Only populate mapping
fields when an actual mapping exists. Record-type CURIEs identify the corresponding
HEW schema class where known.

Project publication review concepts, survey exposure_agents/health_impacts/
geographic_locations/special_topics/event_types, dataset concepts, and project
themes here. Do not create parallel survey or review discovery facets.
For an Amadeus Product, `product_geography_to_hew` in
`crosswalks/amadeus.py` preserves `spatial_extent_descriptor` as
`spatial_coverage` and derives `geographic_locations` only for reviewed whole
descriptors. Unknown or composite descriptions remain unclassified. This is a
partial geography adapter, not a complete Product ingestion pipeline. Project
the resulting enum labels to `hewGeographyConcept`; do not invent aliases or
exact mappings. The CAFE location block has no equivalent named-geography
field. Project the coverage description to native geospatial
`geographicCoverage.otherGeographicCoverage`.
The shared discovery helper also accepts catalog hierarchy entries and simple
plain-text terms. Explicit preferred_label/label/title/name takes precedence,
then a matched HEW Measures title, then the first supplied alias. Unknown CURIEs
without labels remain in the CURIE field and are reported; they never become
human-readable facets. OBO prefixes are canonicalized to uppercase.

### Measures rollup

Match a HEWM CURIE (or its full HEW Measures term IRI) to the pinned packaged
HEW Measures snapshot. Populate hewMeasureLabel/Curie/Alias/ExactMapping.
Follow the term's taxonomy_parent and every transitive class is_a ancestor,
omitting the abstract Category root. Populate hewMeasureParentLabel and
hewMeasureParentCurie with deduplicated values.

For example, HEWM:0000181 produces Drought and the Weather and Environment
parent facets. Taxonomy classes have vocab: CURIEs, not fabricated HEWM numbers.
Plain labels and aliases are not fuzzy-matched to identifiers. Unknown HEWM
identifiers do not acquire guessed parents.

The packaged snapshot records its source revision, schema, version, prefixes,
and CC-BY-4.0 license. Rebuild it from HEW_Measures data/HewMeasures.yaml or its
dist/hew_measures.jsonld export when upgrading the vocabulary. Keep the parent
chain and exact_mappings as well as titles and aliases.

## Geospatial and temporal

Use the installed geospatial block for named geographic coverage, geographic
units, and bounding boxes. Validate numeric coordinate ranges and ordering
before creating a Dataverse record.

The publication projection writes `spatial_coverage` and named-location labels
to separate, deduplicated `geographicCoverage.otherGeographicCoverage` entries.
It no longer emits `hewSpatialCoverage`, which is removed from the custom
definitions. Existing deposits may need migration before reprovisioning. Native country is a
controlled vocabulary, and state and city require a known location type; do not
infer those fields from an unclassified string. Native coverage text does not
replace the facetable HEW broad-region label, aliases or exact-mapping CURIEs.
The native bounding box is an envelope and cannot retain a full WKT or GeoJSON
geometry, geometry type, or environmental-context concept. Keep those in their
HEW fields rather than treating a box or raster cell geometry as equivalent.

hewGeospatial carries geometry type, WKT, GeoJSON, centroid, named location
identifiers, environmental context labels/CURIEs, compact spatial-resolution
summaries, and the dataset spatial-support category. Detailed grid definitions
and support objects remain in the source attachment or linked technical metadata.
Resource-level extent and variable-level support have distinct meanings.
CRS/file metadata uses CAFE fields first.

hewTemporal carries free-text coverage, a dataset-default
`hewDatasetTemporalSupport` compound, and repeated `hewTemporalExtent`
compounds. Extent contains only coverage start/end, timestamp timezone, and
coverage status; timestamps remain text so UTC offsets and sub-day precision
survive, with start inclusive and end exclusive. Resolution, calendar, temporal
alignment, day-boundary convention, aggregation window, and value-support
timezone belong to temporal support, not to the coverage interval. In
particular, retain source calendars such as `daymet_365`; do not normalize them
to Gregorian dates or treat a daily interval as a coverage date. Update cadence
and typical latency are separate dataset properties. The publication crosswalk
validates explicit offsets and interval ordering and moves legacy resolution or
calendar values out of temporal extents into the support compound.

### Dataset variables and distributions

For a geospatial `hewDataResource`, use repeatable
`hewVariableDefinitionEntry` records for canonical variables only. A canonical
variable describes the scientific quantity contained in the dataset independent
of a particular file layout, native name, encoding, or distribution. Keep its
stable `hewVariableId`, source-independent name, meaning, datatype, unit,
measured property, method, and concept mappings together.

Do not provision or populate delivery-level variable fields in the Dataverse
catalog. Native names, delivery units and datatypes, scale factors, offsets,
missing-value sentinels, CF cell methods, variable-specific support, and
distribution membership belong in a separate distribution manifest or linked
technical attachment. This prevents file-specific implementation details from
being mistaken for catalog-level dataset contents.

Use repeatable `hewDistributionEntry` records to keep each access URL together
with its title, `hewDistributionMediaType` (such as `application/x-netcdf` or
`application/vnd.apache.parquet`), and `hewDistributionFormat` (such as NetCDF-4
or Apache Parquet). These are different properties: MIME type identifies the
media type, while format can retain the format name/version. Link distributions
to the variable identifiers they contain when known. Variable definitions, deliveries, distributions, and dataset temporal support
use their structured compounds rather than duplicate JSON fields. Detailed spatial support and grid definitions remain in the source or linked
technical metadata. Preserve complete source JSON-LD and link the distribution
manifest or full data dictionary for details beyond the structured catalog
projection.

Keep run-level provenance and generated-value details in EnVar and link them to
the HEW dataset/product using stable identifiers; do not copy run records onto
every catalog dataset or variable.

## Remaining type-specific information

| Block | Classes/content not covered above |
|---|---|
| hewResource | Catalog resource ID, status, and related resources; processing versions remain in the crosswalk report |
| hewPublication | LiteratureResource study objective; bibliographic fields reuse citation |
| hewDataResource | DatasetResource/CohortResource/SurveyDataset data dictionary, canonical variable definitions, distributions, processing and OMOP linkage |
| hewSurvey | SurveyInstrument constructs/questions, population, administration, EDC, readability, CDE integration and instrument relationships |
| hewSoftware | SoftwareResource language, software type and maintainers; repository/documentation reuse CAFE |
| hewModelResource | ModelResource type and input/output variables |
| hewTool | ToolResource type, maintainers and input/output variables; repository reuses CAFE |
| hewCollection | ResourceCollection membership, scope, curator, source project and version |
| hewProject | Program/Project/FundingSource status, program membership, sponsorship, resource use/production and funding mechanism; award/funder reuse citation |
| hewExposureEstimate | SpatiotemporalExposure variable/source references, value specification, population, uncertainty and quality flags |
| hewCalculation | ProcessingMethod name and description, software/version, and external provenance reference |

Common title/identity, discovery, coverage and CAFE mappings apply to every type.
A class with no extra slots, such as CohortResource, shares its parent dataset
block instead of receiving an empty block.

## Source handling and implementation boundary

MongoDB JSON-LD is the dissemination source; LinkML remains the semantic
authority. Normalize only a temporary view and attach the original source
unchanged. Report unsupported values rather than silently discarding them.
Do not persist an intermediate LinkML serialization.

The executable publication crosswalk uses the new blocks for common discovery,
measure rollup, geographic coverage/geometry and temporal
extent. Its contract is in crosswalks/publication/v1/mapping.yaml.
Other resource types have provisioned fields and the mappings above; their
deposit crosswalks remain separate implementation work.

Install with the metadata-block loader documented in the repository README.
Update Solr fields and reload/reindex after provisioning before verifying
facets. The loader preserves unrelated collection block configuration.

### Entity details

The publication crosswalk maps explicit author, contributor, contact, and funding
details to supported citation fields. Contacts require both a name and email;
funding awards require an explicit award number. Identifiers are never presented
as names or award numbers. Other entity-detail objects and unresolved author
identifiers remain in the unchanged HEW source attachment rather than being
projected into a generic entity-reference block.

### Extraction requests are outside catalog metadata

HEW metadata blocks describe cataloged resources and their reported methods and
provenance. Do not add `ExtractionRequest`, requested-variable selections, request
geometries or time windows, execution options, request status, or request tracking
identifiers. These belong in the service that executes the extraction.

`ProcessingMethod` describes how a resource was produced; it does not carry
execution settings or instructions to run a calculation.

### Processing methods

The `hewCalculation` block now displays as HEW Processing Methods and contains
repeatable `hewProcessingMethod` entries. Each entry keeps the method name and
description with software name/identifier/version and a provenance name, citation,
or identifier. Names and citations remain separate from URI/CURIE fields.

This replaces the former method-type, function, parameter JSON, input/output,
join, extraction, and temporal-window fields. Move detailed execution settings
to Amadeus or the originating workflow and link to its provenance record. Source
datasets continue to use CAFE source-data metadata. The publication crosswalk
projects `processing_methods` into the reduced block. Reload metadata definitions
and update Solr before using these fields; existing server metadata requires a
separate migration to retire previously installed fields.

### Review coding stays in the source

The HEW Review Coding block and its fields are no longer provisioned or projected
to Dataverse. Coding schemes, annotation identifiers and dates, coders/reviewers,
evidence, annotation notes, confidence, and review status remain in the original
source attachment. Named references inside review annotations are also source-only.
Annotations can still supply topic concepts for discovery facets. This does not
change the HEW source data model. Existing Dataverse installations need a separate
migration to retire previously installed review fields.

### Retired low-value fields

The discovery-focused cleanup removes the stale affiliation-context field;
duplicate variable-definition, distribution, and temporal-support JSON; and
legacy standalone variable/property/method/concept/OMOP fields. Use the
repeatable canonical variable-definition, distribution, and
dataset-temporal-support compounds instead. Delivery decoding details (scale
factor, offset, missing-value sentinel, CF cell-method syntax) remain in the
distribution manifest or source attachment. Their structured names, units,
concept mappings, support, and access links remain available. Orphan vocabulary
rows without a corresponding field definition have also been removed.

Full technical information remains in source attachments and linked data
dictionaries. This cleanup changes the Dataverse projection, not the HEW model.
Reload the metadata definitions and update Solr when deploying. Retiring fields
already installed on a server requires a separate migration of existing values.

### Retired technical detail and operational fields

The medium-priority cleanup retires the agent/provenance block, detailed spatial
support/resolution/grid JSON, the delivery grid-definition pointer, and public
catalog/schema/crosswalk/metadata-block version fields. The HEW model is unchanged.
Version context remains available as `report.processing_context` on the crosswalk
result; the original source attachment remains unchanged. Consumers that retain
operational provenance should save that report with their processing records.

Spatial coverage, geometry, CAFE CRS metadata, temporal support, variable support
summaries, and attribution remain available. Native `geographicSpatialResolutionValue` carries
human-readable numeric or administrative resolution summaries, and
`hewSpatialSupportType` describes the dataset's spatial unit. Full support and
grid structures stay in source metadata or linked data dictionaries. Server-side
retirement and migration of installed fields remain separate deployment work.

### Facet selection

Use facets for normalized categories and human-readable concept labels. Free-text
spatial/temporal coverage, survey versions, administration-time strings, exact
readability scores and question counts, and instrument adaptation references
remain available as metadata without facets. Target-population and research-program
references also remain non-faceted; use normalized population tags and topic labels
for categorization instead of raw entity identifiers or inconsistent names.
Ease-of-use values are retained for interpretation but are non-faceted until a
consistent assessment process supports comparisons across instruments.

This pass disables ten weak facets without removing their values or changing
their advanced-search settings. It does not introduce arbitrary numeric bins or
change the HEW source model. Core concept, geography, resource-type, temporal
resolution, population-tag, and software/tool/model category facets remain.
## Field inventory
This inventory covers the definitions shipped in `cafe_custom.tsv`, `geospatial_metadata_blocks.json`, and `hew_custom.tsv`. Types and descriptions are from those definitions. Origin identifies the provisioning definition and only schema correspondences supported by the local mapping workbook and schema annotations; a listed correspondence does not by itself establish an executable import or semantic equivalence. `exact_mappings`, `close_mappings`, and `slot_uri` retain their stated distinctions. Missing evidence is not evidence that no relationship exists. Compound children name their parent; controlled vocabularies and repeatability are indicated in the type. The native geospatial JSON contains a trailing character after the JSON object; the inventory reads its first complete object.

### Origin review sources and interpretation

The reviewed entries below distinguish a source-field definition from a corresponding HEW slot or a candidate projection. Sources: [HEW core schema](../../HEW_Catalog_Data_Model/hew-model/schema/modules/hew_core.yaml), [HEW geospatial schema](../../HEW_Catalog_Data_Model/hew-model/schema/modules/hew_ext_geospatial.yaml), [HEW–Amadeus specification](../../HEW_Catalog_Data_Model/mappings/amadeus/linkml_to_amadeus.yaml), [Amadeus catalog schema](../../amadeus_schema/src/amadeus_schema/schema/amadeus_catalog.yaml), and [publication crosswalk](../accelerator_dataverse_hew/crosswalks/publication/v1/crosswalk.py). Amadeus records `envar:spatial_extent_descriptor`, `envar:native_spatial_resolution_m`, and `envar:native_spatial_resolution_descriptor` as exact mappings for its corresponding Product fields; this is evidence of a declared Amadeus annotation, not proof of identical field serialization. [Biolink GeographicLocation](https://biolink.github.io/biolink-model/docs/GeographicLocation/) has point latitude and longitude; bounding-box edge coordinates are not asserted to be Biolink point properties. Unresolved entries need further evidence; no absence claim is implied.

### CAFE custom

#### `AdditionalMetadataAboutDataset`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `cafeDatasetTerms` | text (controlled vocabulary); repeatable | Terms developed by NIEHS that are applicable to this dataset | CAFE field definition; Derived by the publication crosswalk from matching HEW discovery labels against the CAFE vocabulary; no single schema slot. |

#### `computationalworkflow`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `workflowType` | text (controlled vocabulary); repeatable | The kind of Computational Workflow, which is designed to compose and execute a series of computational or data manipulation steps in a scientific application | CAFE field definition; HEW `software_type` |
| `workflowCodeRepository` | url; repeatable | A link to the repository where the un-compiled, human readable code and related code is located (e.g. GitHub, GitLab, SVN) | CAFE field definition; HEW `repository` |
| `workflowDocumentation` | textbox; repeatable | A link (URL) to the documentation or text describing the Computational Workflow and its use | CAFE field definition; no schema correspondence established |

#### `customCAFEDataSources`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `cafeDerivedFromExistingDataset` | text (controlled vocabulary) | Indicates whether this dataset is derived from one or more identified source datasets; model-produced alone does not imply derivation | CAFE field definition; Export-context flag derived from documented source-dataset lineage; related HEW `source_dataset` / `source_dataset_details`; no direct boolean slot established. |
| `cafeSourceData` | none; repeatable | Information about the source dataset | CAFE field definition; HEW `source_dataset` |
| `cafeSourceDataTitle` | text; child of `cafeSourceData` | The name or title of the dataset from which this Dataset is derived | CAFE field definition; HEW `source_dataset.title` |
| `cafeSourceDataAuthor` | text; repeatable; child of `cafeSourceData` | The author of the source dataset | CAFE field definition; HEW `source_dataset.authors` |
| `cafeSourceDataInstitution` | text; child of `cafeSourceData` | The institution or organization at which the source dataset was created | CAFE field definition; HEW `source_dataset.source_organization` |
| `cafeSourceDataVersionNumber` | text; child of `cafeSourceData` | The version number of the source data | CAFE field definition; HEW `source_dataset.version` |
| `cafeSourceDataDOIOrURL` | url; child of `cafeSourceData` | The unique identifier or web URL to the source dataset | CAFE field definition; HEW `source_dataset.identifiers` |
| `cafeSourceDataLastModifiedDate` | date; child of `cafeSourceData` | The date on which the source dataset was last modified | CAFE field definition; no schema correspondence established |
| `cafeSourceDataDateObtained` | date; child of `cafeSourceData` | The date when this Dataset's depositor obtained the source dataset | CAFE field definition; no schema correspondence established |
| `cafeSourceDataType` | text (controlled vocabulary); child of `cafeSourceData` | A broad categorization of the source data by method of data creation | CAFE field definition; no schema correspondence established |
| `cafeSourceDataTypeOther` | text; child of `cafeSourceData` | A broad categorization of the source data by method of data creation | CAFE field definition; no schema correspondence established |
| `cafeSourceDataSpatialResolution` | none; child of `cafeSourceData` | The horizontal grid spacing of the source data as a number with no unit | CAFE field definition; HEW `source_dataset.quantitative_spatial_resolution` |
| `cafeSourceDataSpatialValue` | float; child of `cafeSourceDataSpatialResolution` | The horizontal grid spacing of the source data as a number with no unit | CAFE field definition; HEW `source_dataset.quantitative_spatial_resolution.resolution_value` |
| `cafeSourceDataSpatialResolutionUnit` | text (controlled vocabulary); child of `cafeSourceData` | The unit of the Spatial Resolution | CAFE field definition; HEW `source_dataset.quantitative_spatial_resolution.resolution_unit`; HEW schema exact mappings `amadeus:resolution_unit`; HEW `GridDefinition.resolution_unit` |
| `cafeSourceDataSpatialResolutionUnitOther` | text; child of `cafeSourceData` | The unit of the Spatial Resolution | CAFE field definition; HEW `source_dataset.quantitative_spatial_resolution.resolution_unit`; HEW schema exact mappings `amadeus:resolution_unit`; HEW `GridDefinition.resolution_unit` |
| `cafeSourceDataTimestep` | text (controlled vocabulary); child of `cafeSourceData` | The temporal frequency of data in the source dataset | CAFE field definition; HEW `source_dataset.temporal_support.temporal_resolution`; HEW schema exact mappings `amadeus:temporal_resolution` |
| `cafeSourceDataTimestepOther` | text; child of `cafeSourceData` | The temporal frequency of data in the source dataset | CAFE field definition; HEW `source_dataset.temporal_support.temporal_resolution`; HEW schema exact mappings `amadeus:temporal_resolution` |
| `cafeSourceDataAttribution` | textbox; child of `cafeSourceData` | Bibliographic references to the source data, which are typically included in the terms of use | CAFE field definition; no schema correspondence established |
| `cafeSourceDataDisclaimer` | textbox; child of `cafeSourceData` | Disclaimer text provided by the source dataset creators | CAFE field definition; no schema correspondence established |

#### `customCAFEDataLocation`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `cafeIncludesGeospatialFile` | text (controlled vocabulary) | Indicates if this Dataset includes a geospatial file (e.g. a raster or vector file) | CAFE field definition; Export-context indicator; not a direct geography slot. Determine from the actual distribution or file. |
| `cafeSpatialReferenceSystem` | none | Information about the coordinate reference system (CRS) of the data | CAFE field definition; HEW `coordinate_reference_system_uri`; HEW schema close mappings `amadeus:crs`; Amadeus `Product.crs` (declared crosswalk); HEW `GeospatialResource.coordinate_reference_system_uri` |
| `cafeSpatialReferenceSystemName` | text; child of `cafeSpatialReferenceSystem` | The name of the coordinate reference system (CRS) used in the deposited data | CAFE field definition; HEW `coordinate_reference_system` |
| `cafeSpatialReferenceSystemURL` | url; child of `cafeSpatialReferenceSystem` | The link to the website with the full coordinate reference system (CRS) information, e.g. https://spatialreference.org/ref/esri/102003/html/ | CAFE field definition; HEW `coordinate_reference_system_uri`; HEW schema close mappings `amadeus:crs`; Amadeus `Product.crs` (declared crosswalk); HEW `GeospatialResource.coordinate_reference_system_uri` |
| `cafeSpatialFileType` | text (controlled vocabulary) | The file type of the geospatial data | CAFE field definition; HEW `spatial_extent.geometry.geometry_type` |
| `cafeSpatialFileTypeOther` | text | The file type of the geospatial data | CAFE field definition; HEW `spatial_extent.geometry.geometry_type` |
| `cafeSpatialResolution` | none | The spatial resolution of the raster data | CAFE field definition; HEW `quantitative_spatial_resolution`; Amadeus `Product.native_spatial_resolution_m` (declared crosswalk); HEW `GeospatialResource.quantitative_spatial_resolution` |
| `cafeSpatialResolutionValue` | float; child of `cafeSpatialResolution` | The number value indicating the horizontal grid spacing of the raster data (e.g. "30" for 30 meter x 30 meter gridded data) | CAFE field definition; HEW `quantitative_spatial_resolution.resolution_value` |
| `cafeSpatialResolutionUnit` | text (controlled vocabulary); child of `cafeSpatialResolution` | The unit for the resolution of the gridded data | CAFE field definition; HEW `quantitative_spatial_resolution.resolution_unit`; HEW schema exact mappings `amadeus:resolution_unit`; HEW `GridDefinition.resolution_unit` |
| `cafeSpatialResolutionUnitOther` | text; child of `cafeSpatialResolution` | The unit for the resolution of the gridded data | CAFE field definition; HEW `quantitative_spatial_resolution.resolution_unit`; HEW schema exact mappings `amadeus:resolution_unit`; HEW `GridDefinition.resolution_unit` |

### Dataverse geospatial

#### `geospatial`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `geographicCoverage` | compound / NONE; repeatable | Information on the geographic coverage of the data. Includes the total geographic scope of the data. | Dataverse geospatial field definition; HEW `spatial_coverage` and `spatial_extent.named_locations`; candidate projection of coverage text and named places. |
| `country` | controlledVocabulary / TEXT; child of `geographicCoverage` | The country or nation that the Dataset is about. | Dataverse geospatial field definition; Candidate HEW `spatial_extent.named_locations` (`GeographicLocation.name` and `location_type`); match the Dataverse country vocabulary. HEW class uses `biolink:GeographicLocation`; a location is not necessarily a country. |
| `state` | primitive / TEXT; child of `geographicCoverage` | The state or province that the Dataset is about. Use GeoNames for correct spelling and avoid abbreviations. | Dataverse geospatial field definition; Candidate HEW `spatial_extent.named_locations` (`GeographicLocation.name`, `location_type`); requires state or province evidence. |
| `city` | primitive / TEXT; child of `geographicCoverage` | The name of the city that the Dataset is about. Use GeoNames for correct spelling and avoid abbreviations. | Dataverse geospatial field definition; Candidate HEW `spatial_extent.named_locations` (`GeographicLocation.name`, `location_type`); requires city evidence. |
| `otherGeographicCoverage` | primitive / TEXT; child of `geographicCoverage` | Other information on the geographic coverage of the data. | Dataverse geospatial field definition; HEW `spatial_coverage`; HEW schema close mappings `amadeus:spatial_extent_descriptor`; Amadeus `Product.spatial_extent_descriptor` (declared crosswalk); HEW `GeospatialResource.spatial_coverage` |
| `geographicUnit` | primitive / TEXT; repeatable | Lowest level of geographic aggregation covered by the Dataset, e.g., village, county, region. | Dataverse geospatial field definition; Candidate HEW `administrative_spatial_resolution.administrative_level` or `spatial_support.administrative_level`; only when the lowest aggregation level is established. |
| `geographicBoundingBox` | compound / NONE; repeatable | The fundamental geometric description for any Dataset that models geography is the geographic bounding box. It describes the minimum box, defined by west and east longitudes and north and south latitudes, which includes the largest geographic extent of the  Dataset's geographic coverage. This element is used in the first pass of a coordinate-based search. Inclusion of this element in the codebook is recommended, but is required if the bound polygon box is included. | Dataverse geospatial field definition; HEW `spatial_extent.bounding_box` (WGS84); HEW Amadeus export specification maps it to `Product.spatial_extent_bbox_wkt` with CRS and envelope handling. Bounding box is not full footprint geometry. |
| `westLongitude` | primitive / TEXT; child of `geographicBoundingBox` | Westernmost coordinate delimiting the geographic extent of the Dataset. A valid range of values,  expressed in decimal degrees, is -180.0 <= West  Bounding Longitude Value <= 180.0. | Dataverse geospatial field definition; HEW `spatial_extent.bounding_box.west` (WGS84); Amadeus `Product.spatial_extent_bbox_wkt` via envelope parsing and CRS validation. |
| `eastLongitude` | primitive / TEXT; child of `geographicBoundingBox` | Easternmost coordinate delimiting the geographic extent of the Dataset. A valid range of values,  expressed in decimal degrees, is -180.0 <= East Bounding Longitude Value <= 180.0. | Dataverse geospatial field definition; HEW `spatial_extent.bounding_box.east` (WGS84); Amadeus `Product.spatial_extent_bbox_wkt` via envelope parsing and CRS validation. |
| `northLatitude` | primitive / TEXT; child of `geographicBoundingBox` | Northernmost coordinate delimiting the geographic extent of the Dataset. A valid range of values,  expressed in decimal degrees, is -90.0 <= North Bounding Latitude Value <= 90.0. | Dataverse geospatial field definition; HEW `spatial_extent.bounding_box.north` (WGS84); Amadeus `Product.spatial_extent_bbox_wkt` via envelope parsing and CRS validation. |
| `southLatitude` | primitive / TEXT; child of `geographicBoundingBox` | Southernmost coordinate delimiting the geographic extent of the Dataset. A valid range of values,  expressed in decimal degrees, is -90.0 <= South Bounding Latitude Value <= 90.0. | Dataverse geospatial field definition; HEW `spatial_extent.bounding_box.south` (WGS84); Amadeus `Product.spatial_extent_bbox_wkt` via envelope parsing and CRS validation. |
| `geographicReferenceSystemInfo` | compound / NONE; repeatable | The spatial and temporal reference systems used in the Dataset | Dataverse geospatial field definition; Candidate HEW `coordinate_reference_system_uri`; HEW specification maps it to Amadeus `Product.crs`. Parse authority and code explicitly. |
| `geographicReferenceSystemCode` | primitive / TEXT; child of `geographicReferenceSystemInfo` | An alphanumeric identifier for the reference system for the Dataset | Dataverse geospatial field definition; Candidate code parsed from HEW `coordinate_reference_system_uri` or Amadeus `Product.crs`; retain authority separately. |
| `geographicReferenceSystemCodeSpace` | primitive / TEXT; child of `geographicReferenceSystemInfo` | The namespace of the system in which the reference system code is valid | Dataverse geospatial field definition; Candidate authority parsed from HEW `coordinate_reference_system_uri` or Amadeus `Product.crs`; retain code separately. |
| `geographicSpatialResolution` | compound / NONE; repeatable | The density of spatial data in the resource, or the range of resolutions in which a Dataset may be used. NOTE: This element should be repeated when describing upper and lower range | Dataverse geospatial field definition; HEW `spatial_resolution` or `quantitative_spatial_resolution`; Amadeus `Product.native_spatial_resolution_descriptor` or `Product.native_spatial_resolution_m` as applicable. Preserve resolution meaning and units. |
| `geographicSpatialResolutionValue` | primitive / TEXT; child of `geographicSpatialResolution` | The resource's spatial resolution, expressed as a value or as a brief textual description | Dataverse geospatial field definition; HEW `spatial_resolution`; HEW schema exact mappings `amadeus:native_spatial_resolution_descriptor`; Amadeus `Product.native_spatial_resolution_descriptor` (declared crosswalk); HEW `GeospatialResource.spatial_resolution` |
| `geographicSpatialResolutionType` | controlledVocabulary / TEXT; child of `geographicSpatialResolution` | Format in which the spatial resolution value is expressed | Dataverse geospatial field definition; Candidate derived from the representation and vocabulary of HEW resolution; no direct equivalence established. |
| `geographicSpatialResolutionUnitOfMeasure` | primitive / TEXT; child of `geographicSpatialResolution` | If the spatial resolution value is expressed as a distance, the unit of measure that corresponds to that value | Dataverse geospatial field definition; Candidate HEW `quantitative_spatial_resolution.resolution_unit`; Amadeus `Product.native_spatial_resolution_m` implies metres. Do not infer units for a free-text descriptor. |
| `geographicResourceType` | controlledVocabulary / TEXT | The type of geospatial data resource that is described in this Dataset record | Dataverse geospatial field definition; Candidate Amadeus `Product.native_format` / HEW distribution format only if the native vocabulary denotes the same resource type; not interchangeable by default. |
| `geographicReferenceDate` | compound / NONE; repeatable | A date which is used to help identify the resource | Dataverse geospatial field definition; no schema correspondence established |
| `geographicReferenceDateValue` | primitive / DATE; child of `geographicReferenceDate` | A date which is used to help identify the resource | Dataverse geospatial field definition; no schema correspondence established |
| `geographicReferenceDateType` | controlledVocabulary / TEXT; child of `geographicReferenceDate` | The type of date represented in the Date field | Dataverse geospatial field definition; no schema correspondence established |
| `geographicDataLineageStatement` | primitive / TEXTBOX | A statement about the Dataset's lineage | Dataverse geospatial field definition; Candidate descriptive summary from HEW `processing_methods` and `provenance_reference_details`; provenance links and structured relationships must remain distinct. |
| `geographicProcessStep` | primitive / TEXTBOX; repeatable | A description of the processes performed on the data as part of the Dataset's processing history | Dataverse geospatial field definition; Candidate HEW `processing_methods` descriptive metadata; a catalog-level description is not a complete execution history. |
| `geographicSpatialRepresentationType` | controlledVocabulary / TEXT | The type of spatial representation of the data in the Dataset | Dataverse geospatial field definition; no schema correspondence established |
| `geometricObjectCount` | primitive / INT | Vector data only: Total number of geometric objects in the Dataset | Dataverse geospatial field definition; no schema correspondence established |
| `geometricObjectType` | controlledVocabulary / TEXT | Vector data only: The type of geometric objects (or shapes) that make up the structure of the vector Dataset | Dataverse geospatial field definition; Candidate HEW `spatial_extent.geometry.geometry_type`; match native controlled vocabulary and verify object versus footprint semantics. |
| `geographicNumberOfDimensions` | primitive / INT | Raster/grid data only: The number of independent spatio-temporal axes, or dimensions, represented in the Dataset | Dataverse geospatial field definition; no schema correspondence established |
| `geographicAxisDimensionProperties` | compound / NONE; repeatable | Raster/grid data only: Information about spatial-temporal axis properties (dimensions).  NOTE: A raster Dataset will usually have 2+ dimensions. Repeat this field to describe all dimensions represented in the Dataset | Dataverse geospatial field definition; Candidate HEW `GridDefinition` and Amadeus `GridDefinition`; produce one entry per known axis and preserve axis identity. |
| `geographicDimensionNameType` | controlledVocabulary / TEXT; child of `geographicAxisDimensionProperties` | Raster/grid data only: Name/type for one of the spatial-temporal axis represented in the Dataset | Dataverse geospatial field definition; Candidate axis identity derived from HEW and Amadeus `GridDefinition` x/y fields; match the native controlled vocabulary explicitly. |
| `geographicDimensionSize` | primitive / INT; child of `geographicAxisDimensionProperties` | Number of elements along the axis | Dataverse geospatial field definition; Candidate HEW `GridDefinition.n_columns` / `n_rows`, mapped to Amadeus `GridDefinition.n_columns` / `n_rows`; use the correct axis. |
| `geographicResolution` | primitive / FLOAT; child of `geographicAxisDimensionProperties` | A decimal value representing a dimension's degree of detail, i.e. the size of the area that corresponds to a single data element along a Dataset's axis. | Dataverse geospatial field definition; Candidate HEW `GridDefinition.resolution_x` / `resolution_y`, mapped to the corresponding Amadeus grid fields; retain axis and units. |
| `geographicResolutionUnitOfMeasure` | primitive / TEXT; child of `geographicAxisDimensionProperties` | Resolution unit of measure for the dimension resolution value | Dataverse geospatial field definition; Candidate HEW and Amadeus `GridDefinition.resolution_unit`; preserve native unit and axis. |
| `geographicCellGeometry` | controlledVocabulary / TEXT | Raster/grid data only: Identification of raster data in this Dataset | Dataverse geospatial field definition; Candidate HEW `spatial_support.support_type` / Amadeus `Product.spatial_support_type` only for a verified raster-cell semantic match; do not infer from footprint geometry. |
| `geographicDistribution` | compound / NONE; repeatable | Distribution links are URLs that can be used to access the Dataset | Dataverse geospatial field definition; HEW `distributions` (Distribution); publication crosswalk projects distribution links here. |
| `geographicDistributionLink` | primitive / TEXT; child of `geographicDistribution` | The distribution link is a URL that can be used to access the datase | Dataverse geospatial field definition; HEW `distributions.url`; publication crosswalk also accepts `access_url` or `download_url`. |
| `geographicDistributionLinkLabel` | primitive / TEXT; child of `geographicDistribution` | A descriptive label for the distribution link | Dataverse geospatial field definition; HEW `distributions.title` or another explicit distribution label; publication crosswalk uses documented fallbacks. |
| `geographicProtocol` | primitive / TEXT; child of `geographicDistribution` | The service or transfer protocol associated with the distribution link URL | Dataverse geospatial field definition; Derived from the explicit distribution protocol or URL scheme by the publication crosswalk; no direct HEW slot asserted. |

### HEW custom

#### `hewDiscovery`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewResourceType` | text | Record Type | HEW custom field definition; HEW `resource_type` |
| `hewResourceTypeExactMapping` | text; repeatable | Record Type Exact Mapping CURIE | HEW custom field definition; HEW `resource_type` |
| `hewExposureConcept` | text; repeatable | Exposure Label | HEW custom field definition; HEW `exposure_agents` |
| `hewExposureAlias` | text; repeatable | Exposure Alias | HEW custom field definition; HEW `exposure_agents` |
| `hewExposureExactMapping` | text; repeatable | Exposure Exact Mapping CURIE | HEW custom field definition; HEW `exposure_agents` |
| `hewHealthImpactConcept` | text; repeatable | Health Impact Label | HEW custom field definition; HEW `health_impacts` |
| `hewHealthImpactAlias` | text; repeatable | Health Impact Alias | HEW custom field definition; HEW `health_impacts` |
| `hewHealthImpactExactMapping` | text; repeatable | Health Impact Exact Mapping CURIE | HEW custom field definition; HEW `health_impacts` |
| `hewGeographyConcept` | text; repeatable | Geography Label | HEW custom field definition; HEW `geographic_locations`; HEW GeographicLocation class is aligned with `biolink:GeographicLocation`; geographic_locations is a separate enum |
| `hewGeographyAlias` | text; repeatable | Geography Alias | HEW custom field definition; HEW `geographic_locations`; HEW GeographicLocation class is aligned with `biolink:GeographicLocation`; geographic_locations is a separate enum |
| `hewGeographyExactMapping` | text; repeatable | Geography Exact Mapping CURIE | HEW custom field definition; HEW `geographic_locations`; HEW GeographicLocation class is aligned with `biolink:GeographicLocation`; geographic_locations is a separate enum |
| `hewTopicConcept` | text; repeatable | Topic Label | HEW custom field definition; HEW `special_topics` |
| `hewTopicAlias` | text; repeatable | Topic Alias | HEW custom field definition; HEW `special_topics` |
| `hewTopicExactMapping` | text; repeatable | Topic Exact Mapping CURIE | HEW custom field definition; HEW `special_topics` |
| `hewEvent` | text; repeatable | Event or disaster labels relevant to the resource; free text with no controlled vocabulary specified | HEW custom field definition; HEW `event_types` |
| `hewDataToolConcept` | text; repeatable | Data or Tool Label | HEW custom field definition; HEW `annotations.data_tool_method_annotations.data_resource_types` |
| `hewDataToolAlias` | text; repeatable | Data or Tool Alias | HEW custom field definition; HEW `annotations.data_tool_method_annotations.data_resource_types` |
| `hewDataToolExactMapping` | text; repeatable | Data or Tool Exact Mapping CURIE | HEW custom field definition; HEW `annotations.data_tool_method_annotations.data_resource_types` |
| `hewModelExactMapping` | text; repeatable | Model Exact Mapping CURIE | HEW custom field definition; HEW `annotations.data_tool_method_annotations.model_types` |
| `hewGeographicFeature` | text; repeatable | Geographic Feature | HEW custom field definition; HEW `geographic_features` |
| `hewMeasureLabel` | text; repeatable | Matched HEW_Measures term or transitive taxonomy ancestor; omit the abstract Category root | HEW custom field definition; Derived by matching HEWM identifiers to the packaged HEW Measures vocabulary term title. |
| `hewMeasureAlias` | text; repeatable | Matched HEW_Measures term or transitive taxonomy ancestor; omit the abstract Category root | HEW custom field definition; Derived from the matched HEW Measures term aliases. |
| `hewMeasureExactMapping` | text; repeatable | Matched HEW_Measures term or transitive taxonomy ancestor; omit the abstract Category root | HEW custom field definition; Derived from HEW Measures and explicit concept exact mappings; preserve mapping provenance. |
| `hewMeasureParentLabel` | text; repeatable | Matched HEW_Measures term or transitive taxonomy ancestor; omit the abstract Category root | HEW custom field definition; Derived from HEW Measures taxonomy parents and transitive ancestors, excluding the abstract root. |

#### `hewResource`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewResourceId` | text | HEW Resource Identifier | HEW custom field definition; HEW `id` |
| `hewResourceStatus` | text | HEW Resource Status | HEW custom field definition; HEW `status` |
| `hewRelatedResource` | text; repeatable | Related HEW Resource | HEW custom field definition; HEW `related_resources` |

#### `hewGeospatial`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewGeometryType` | text; repeatable | Geometry Type | HEW custom field definition; HEW `spatial_extent.geometry.geometry_type` |
| `hewGeometryWkt` | textbox; repeatable | Geometry WKT | HEW custom field definition; HEW `spatial_extent.geometry.wkt` |
| `hewGeometryGeoJson` | textbox; repeatable | Geometry GeoJSON | HEW custom field definition; HEW `spatial_extent.geometry.geojson` |
| `hewEnvironmentalContext` | text; repeatable | Environmental Context Label | HEW custom field definition; HEW `spatial_extent.environmental_context` |
| `hewSpatialSupportType` | text; repeatable | Category of spatial unit represented by a dataset value, such as point or raster grid cell. | HEW custom field definition; HEW `spatial_support.support_type`; HEW schema declares exact mapping `amadeus:spatial_support_type`. |

#### `hewTemporal`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewDatasetTemporalSupport` | none | Dataset defaults for the time intervals represented by values, separate from coverage dates | HEW custom field definition; HEW `temporal_support` |
| `hewTemporalResolution` | text; child of `hewDatasetTemporalSupport` | Temporal resolution of the dataset's default value support | HEW custom field definition; HEW `temporal_support.temporal_resolution`; HEW schema exact mappings `amadeus:temporal_resolution`; Amadeus `Product.temporal_resolution` (declared crosswalk); HEW `GeospatialResource.temporal_support.temporal_resolution` |
| `hewTemporalCalendar` | text; child of `hewDatasetTemporalSupport` | Calendar used to interpret the dataset's default value support, including non-Gregorian calendars | HEW custom field definition; HEW `temporal_support.calendar`; HEW schema exact mappings `amadeus:calendar`; Amadeus `Product.calendar` (declared crosswalk); HEW `GeospatialResource.temporal_support.calendar` |
| `hewTemporalAlignment` | text; child of `hewDatasetTemporalSupport` | Convention locating each value's interval or instant relative to its timestamp | HEW custom field definition; HEW `temporal_support.temporal_alignment`; HEW schema exact mappings `amadeus:temporal_alignment`; Amadeus `Product.temporal_alignment` (declared crosswalk); HEW `GeospatialResource.temporal_support.temporal_alignment` |
| `hewDayBoundaryConvention` | text; child of `hewDatasetTemporalSupport` | Local, UTC, or other convention defining daily interval boundaries | HEW custom field definition; HEW `temporal_support.day_boundary_convention`; HEW schema exact mappings `amadeus:day_boundary_convention`; Amadeus `Product.day_boundary_convention` (declared crosswalk); HEW `GeospatialResource.temporal_support.day_boundary_convention` |
| `hewAggregationWindow` | text; child of `hewDatasetTemporalSupport` | ISO 8601 duration over which a value is aggregated, such as P1D or PT1H | HEW custom field definition; HEW `temporal_support.aggregation_window`; HEW schema exact mappings `amadeus:aggregation_window_iso` |
| `hewDatasetTemporalTimezone` | text; child of `hewDatasetTemporalSupport` | Timezone used to interpret dataset value intervals, distinct from timestamp offsets | HEW custom field definition; HEW `temporal_support.timezone` |
| `hewTemporalExtent` | none; repeatable | Temporal coverage interval(s), not the resolution or aggregation semantics of values | HEW custom field definition; HEW `temporal_extent` |
| `hewTemporalStart` | text; child of `hewTemporalExtent` | Inclusive start of the dataset's temporal coverage | HEW custom field definition; HEW `temporal_extent.start_time`; HEW schema close mappings `amadeus:valid_time_start`; Amadeus `Product.temporal_coverage_start` (declared crosswalk); HEW `GeospatialResource.temporal_extent.start_time` |
| `hewTemporalEnd` | text; child of `hewTemporalExtent` | Exclusive end of the dataset's temporal coverage | HEW custom field definition; HEW `temporal_extent.end_time`; HEW schema close mappings `amadeus:valid_time_end`; Amadeus `Product.temporal_coverage_end` (declared crosswalk); HEW `GeospatialResource.temporal_extent.end_time` |
| `hewTemporalTimezone` | text; child of `hewTemporalExtent` | Timezone or UTC offset associated with coverage timestamps | HEW custom field definition; HEW `temporal_extent.timezone` |

#### `hewPublication`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewStudyObjective` | textbox | Objective of the study represented by the resource | HEW custom field definition; HEW `study_objective` |

#### `hewDataResource`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewDataDictionaryUrl` | url | URL for the data dictionary associated with the resource | HEW custom field definition; HEW `data_dictionary.url` |
| `hewDistributionUrl` | url; repeatable | URL for a downloadable, API, service, or object distribution | HEW custom field definition; HEW `distributions.url` |
| `hewProcessingLevel` | text (controlled vocabulary) | Processing or derivation level of a dataset | HEW custom field definition; HEW `processing_level` |
| `hewExternalExposureLinkage` | textbox; repeatable | OMOP or Gaia external-exposure linkage metadata | HEW custom field definition; HEW `external_exposure_linkage` |
| `hewVariableDefinitionEntry` | none; repeatable | One repeatable canonical definition of a variable or data element contained in the dataset | HEW custom field definition; HEW `variables` |
| `hewVariableId` | text; child of `hewVariableDefinitionEntry` | Stable identifier for this canonical variable | HEW custom field definition; HEW `variables.id` |
| `hewVariableName` | text; repeatable; child of `hewVariableDefinitionEntry` | Source-independent name of the canonical variable | HEW custom field definition; HEW `variables.name` |
| `hewVariableLabel` | text; repeatable; child of `hewVariableDefinitionEntry` | Human-readable label for the variable or field | HEW custom field definition; HEW `variables.title` |
| `hewVariableDescription` | textbox; repeatable; child of `hewVariableDefinitionEntry` | Meaning and interpretation of the variable or field | HEW custom field definition; HEW `variables.description` |
| `hewVariableRole` | text; repeatable; child of `hewVariableDefinitionEntry` | Role in the data layout, such as identifier, measure, dimension, or coordinate | HEW custom field definition; no schema correspondence established |
| `hewVariableDataType` | text; repeatable; child of `hewVariableDefinitionEntry` | Data type of values in the variable or field | HEW custom field definition; HEW `variables.data_type` |
| `hewVariableUnit` | text; repeatable; child of `hewVariableDefinitionEntry` | Unit of the values, preferably UCUM when available | HEW custom field definition; HEW `variables.unit` |
| `hewVariableMeasuredProperty` | text; repeatable; child of `hewVariableDefinitionEntry` | Ontology identifier for the environmental property represented | HEW custom field definition; HEW `environmental_variables.measured_property` |
| `hewVariableMeasurementMethod` | text; repeatable; child of `hewVariableDefinitionEntry` | Identifier or description of the measurement, retrieval, or derivation method | HEW custom field definition; HEW `environmental_variables.measurement_method` |
| `hewVariableConceptMapping` | text; repeatable; child of `hewVariableDefinitionEntry` | External ontology CURIE or URI mapping for the variable | HEW custom field definition; HEW `variables.concept_mappings` |
| `hewVariableOmopConceptId` | int; child of `hewVariableDefinitionEntry` | OMOP concept identifier when available | HEW custom field definition; HEW `environmental_variables.omop_concept_binding.omop_concept_id` |
| `hewVariableOmopConceptStatus` | text (controlled vocabulary); child of `hewVariableDefinitionEntry` | Status of the OMOP concept binding | HEW custom field definition; HEW `environmental_variables.omop_concept_binding.concept_status` |
| `hewDistributionEntry` | none; repeatable | One repeatable data access or file representation of the dataset | HEW custom field definition; HEW `distributions` |
| `hewDistributionId` | text; child of `hewDistributionEntry` | Stable identifier for this distribution | HEW custom field definition; HEW `distributions.id` |
| `hewDistributionTitle` | text; repeatable; child of `hewDistributionEntry` | Human-readable title for this distribution | HEW custom field definition; HEW `distributions.title` |
| `hewDistributionEntryUrl` | url; repeatable; child of `hewDistributionEntry` | URL for this specific downloadable file, API, service, or object | HEW custom field definition; HEW `distributions.url` |
| `hewDistributionMediaType` | text; repeatable; child of `hewDistributionEntry` | Internet media type (MIME type) of the distributed representation | HEW custom field definition; HEW `distributions.media_type` |
| `hewDistributionFormat` | text; repeatable; child of `hewDistributionEntry` | Human-readable or registered format name/version of the distribution | HEW custom field definition; HEW `distributions.format` |
| `hewSurveyInstrument` | text; repeatable | Survey Instrument Identifier | HEW custom field definition; HEW `survey_instruments` |
| `hewDatasetPopulation` | text; repeatable | Dataset Population | HEW custom field definition; HEW `population` |

#### `hewSurvey`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewSurveyVersion` | text | Version of the survey instrument | HEW custom field definition; HEW `version` |
| `hewSurveyConstruct` | text; repeatable | Construct, domain, or scale measured by the survey | HEW custom field definition; HEW `survey_constructs` |
| `hewSurveyQuestion` | textbox; repeatable | Question, item, or prompt in the survey instrument | HEW custom field definition; HEW `survey_questions` |
| `hewSurveyTargetPopulation` | text | Population targeted by the survey instrument | HEW custom field definition; HEW `target_population` |
| `hewSurveyPopulationTag` | text; repeatable | Controlled population tag for the survey resource | HEW custom field definition; HEW `population_tags` |
| `hewSurveyAdministeredBy` | text (controlled vocabulary) | Person or role administering the survey | HEW custom field definition; HEW `administered_by` |
| `hewSurveyAdministrationMode` | text (controlled vocabulary) | Mode used to administer the survey | HEW custom field definition; HEW `administration_mode` |
| `hewSurveyAdministrationTime` | text | Expected time required to complete or administer the survey | HEW custom field definition; HEW `administration_time` |
| `hewSurveyEaseOfUse` | text (controlled vocabulary) | Ease of use of the survey instrument | HEW custom field definition; HEW `ease_of_use` |
| `hewSurveyElectronicDataCapture` | text (controlled vocabulary) | Electronic data-capture system used by the survey | HEW custom field definition; HEW `electronic_data_capture` |
| `hewSurveyReadabilityLevel` | float | Flesch-Kincaid grade level of the survey instrument | HEW custom field definition; HEW `readability_level` |
| `hewSurveyQuestionCount` | text | Number or number range of questions in the survey instrument | HEW custom field definition; HEW `question_count` |
| `hewSurveyCdeIntegration` | text | Whether the survey integrates Common Data Elements | HEW custom field definition; HEW `cde_integration` |
| `hewSurveyAdaptedFrom` | text; repeatable | Resource, template, or instrument from which the survey was adapted | HEW custom field definition; HEW `adapted_from` |
| `hewSurveyResearchProgram` | text; repeatable | Research program or funding initiative associated with the survey | HEW custom field definition; HEW `research_program` |

#### `hewSoftware`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewProgrammingLanguage` | text | Programming Language | HEW custom field definition; HEW `programming_language` |
| `hewSoftwareType` | text | Software Type | HEW custom field definition; HEW `software_type` |
| `hewSoftwareMaintainer` | text; repeatable | Maintainer Identifier | HEW custom field definition; HEW `maintainers` |

#### `hewModelResource`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewModelType` | text | Model Type | HEW custom field definition; HEW `model_type` |
| `hewModelInput` | text; repeatable | Input Variable | HEW custom field definition; HEW `input_variables` |
| `hewModelOutput` | text; repeatable | Output Variable | HEW custom field definition; HEW `output_variables` |

#### `hewTool`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewToolType` | text | Tool Type | HEW custom field definition; HEW `tool_type` |
| `hewToolMaintainer` | text; repeatable | Maintainer Identifier | HEW custom field definition; HEW `maintainers` |
| `hewToolInput` | text; repeatable | Input Variable | HEW custom field definition; HEW `input_variables` |
| `hewToolOutput` | text; repeatable | Output Variable | HEW custom field definition; HEW `output_variables` |

#### `hewCollection`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewCollectionMember` | text; repeatable | Collection Member Identifier | HEW custom field definition; HEW `collection_members` |
| `hewCollectionScope` | text | Collection Scope | HEW custom field definition; HEW `collection_scope` |
| `hewCollectionCurator` | text | Curator Identifier | HEW custom field definition; HEW `curator` |
| `hewCollectionSourceProject` | text | Source Project Identifier | HEW custom field definition; HEW `source_project` |
| `hewCollectionVersion` | text | Collection Version | HEW custom field definition; HEW `version` |

#### `hewProject`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewProjectStatus` | text | Project Status | HEW custom field definition; HEW `status` |
| `hewParentProgram` | text; repeatable | Parent Program Identifier | HEW custom field definition; HEW `part_of_programs` |
| `hewSponsoringOrganization` | text; repeatable | Sponsoring Organization Identifier | HEW custom field definition; HEW `sponsoring_organizations` |
| `hewUsesResource` | text; repeatable | Uses Resource Identifier | HEW custom field definition; HEW `uses_resources` |
| `hewProducesResource` | text; repeatable | Produces Resource Identifier | HEW custom field definition; HEW `produces_resources` |
| `hewFundingMechanism` | text | Funding Mechanism | HEW custom field definition; HEW `funding_mechanism` |

#### `hewExposureEstimate`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewExposureVariable` | text | Exposure Variable Identifier | HEW custom field definition; HEW `exposure_variable` |
| `hewExposureSourceDataset` | text | Source Dataset Identifier | HEW custom field definition; HEW `source_dataset` |
| `hewExposureSourceVariable` | text; repeatable | Source Variable Identifier | HEW custom field definition; HEW `source_variables` |
| `hewExposureValue` | textbox | Value Specification JSON | HEW custom field definition; HEW `value_specification` |
| `hewExposurePopulation` | text | Population or Cohort Identifier | HEW custom field definition; HEW `population_or_cohort` |
| `hewExposureUncertainty` | text | Uncertainty | HEW custom field definition; HEW `uncertainty` |
| `hewExposureQualityFlag` | text; repeatable | Quality Flag | HEW custom field definition; HEW `quality_flags` |

#### `hewCalculation`

| Field name | Type | Description | Origin and documented correspondence |
|---|---|---|---|
| `hewProcessingMethod` | none; repeatable | A brief description of how the resource was produced, with software and a link to detailed provenance. | HEW custom field definition; HEW `processing_methods` (ProcessingMethod); catalog-level description, not execution history. |
| `hewMethodName` | text; child of `hewProcessingMethod` | Plain name of the processing or derivation method. | HEW custom field definition; HEW `processing_methods.name`. |
| `hewMethodDescription` | textbox; child of `hewProcessingMethod` | Summary of how the resource was produced. | HEW custom field definition; HEW `processing_methods.description`. |
| `hewMethodSoftwareIdentifier` | text; child of `hewProcessingMethod` | Optional URI or CURIE of the software. | HEW custom field definition; HEW `processing_methods.software` or `software_details.reference_id`. |
| `hewMethodSoftwareName` | text; child of `hewProcessingMethod` | Plain name of the software. | HEW custom field definition; HEW `processing_methods.software_details.name`. |
| `hewMethodSoftwareDescription` | textbox; child of `hewProcessingMethod` | Description of the software when a name or identifier is unavailable. | HEW custom field definition; HEW `processing_methods.software_details.description`. |
| `hewMethodSoftwareVersion` | text; child of `hewProcessingMethod` | Version of the software used. | HEW custom field definition; HEW `processing_methods.software_version`. |
| `hewMethodProvenanceIdentifier` | text; child of `hewProcessingMethod` | Optional URI or CURIE linking to detailed external provenance. | HEW custom field definition; HEW `processing_methods.provenance_reference` or `provenance_reference_details.reference_id`. |
| `hewMethodProvenanceName` | text; child of `hewProcessingMethod` | Plain name of the external provenance record. | HEW custom field definition; HEW `processing_methods.provenance_reference_details.name`. |
| `hewMethodProvenanceDescription` | textbox; child of `hewProcessingMethod` | Description or citation for the external provenance record. | HEW custom field definition; HEW `processing_methods.provenance_reference_details.description`. |
