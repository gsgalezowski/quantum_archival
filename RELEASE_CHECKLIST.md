# Manual verification before publishing v1.0.0

- [x] Inspect restored page 30 against the source scan and confirm line order and characters; the author confirmed that all 100 TXT transcriptions were checked against their scans.
- [x] Validate all 100 manifest rows against the embedded PAGE-XML source image identifiers, file paths, sizes, and SHA-256 values. Retain `content_year_mentions` and `genre_signal` explicitly as machine-extracted signals rather than author-verified descriptions.
- [x] Restore local identifier 96 and document the author-curated 100-page working corpus.
- [x] Record the author's confirmation that all 100 TXT transcriptions were manually checked against their scans; preserve PAGE-XML and Transkribus status separately as parallel workflow metadata.
- [x] Preserve the mapping from every local TXT/XML identifier to the source image filename embedded in its PAGE-XML and the archival-unit URL. Transient Transkribus URLs are not used as archival identifiers.
- [ ] If any future release includes source images, check the current item-level description for a specific reuse restriction and preserve a dated copy or screenshot. The present v1.0.0 release contains no source images or raster excerpts.
- [x] Preserve the completed 480-row token audit and its recorded annotator; retain CRediT and the AI declaration for the author's final reading. The non-deposited image-pilot selections are not used as a release-verification claim.
- [x] Remove historical `article/` from the v1.0.0 working tree and archive because it reports the earlier 99-page run; preserve it through the prior tag/version and a local recovery copy.
- [x] Remove `page_with_line_annotations.png` and `word_segmentation_examples.png`, which reproduced archival raster content, while retaining their generation script for authorised local use.
- [x] Reserve a DOI for the new Zenodo version, set resource type to Dataset, and replace the concept DOI in the `doi` field of `CITATION.cff` with the exact new version DOI. Version DOI: `10.5281/zenodo.22695369`.
- [x] Add the actual `date-released` to `CITATION.cff` when the Zenodo publication date is known: `2026-09-10`.
- [x] Update README, manuscript, response letter, Zenodo metadata, CFF, release tag, title, version, and publication date so they match exactly.
- [ ] Publish a Git tag (recommended `v1.0.0`) and archive that exact tag on Zenodo.
- [x] Rerun the text workflow in a clean environment and record Python/package versions, operating system, CPU/RAM, seeds, split identifiers, commands, and output hashes in `REPRODUCIBILITY_ENVIRONMENT.md`.
- [x] Remove the non-schema Transkribus extension and temporary access/account fields, preserve stable identifiers in the sidecar/manifest, normalise decimal coordinates, and validate 100/100 public XML files against the official PAGE 2013-07-15 XSD.
