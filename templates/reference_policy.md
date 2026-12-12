# Reference Policy

References are a hard gate in `PES-trans-writer`.

## Storage rule

- All references must be stored in `paper/refs.bib`.
- The manuscript must use BibTeX citation keys from `refs.bib` only.
- Do not write a manual `thebibliography` block.
- Do not insert `\cite{todo}` or any other fake citation key. Use a LaTeX comment such as `% TODO citation: verified reference needed on DER aggregation` until the reference is verified.

## Verification rule

Verify the publication against a primary publisher, proceedings, or DOI/Crossref record. Check the relevant passage before using it to support a technical claim. Use Google Scholar for discovery where available; log an unavailable check honestly and rely on a verified primary source. Verify the title, authors, venue, and date. Include volume, issue, or pages only when assigned. If a source cannot be checked, leave it uncited and flag the gap.

## Preferred venues

Prefer high-recognition sources that are appropriate for the claim:

- IEEE Transactions series, especially PES-related journals.
- AI top venues such as NeurIPS, ICML, ICLR, AAAI, IJCAI, KDD, JMLR, and related top journals/conferences.
- Operations research, economics, and energy economics journals such as `Operations Research`, `Management Science`, `Manufacturing & Service Operations Management`, `Transportation Science`, `Energy Economics`, and `The Energy Journal`.

## Excluded or discouraged sources

Do not use MDPI, warning-list journals, predatory journals, unverifiable venues, low-recognition proceedings, or references that merely decorate a sentence without supporting a specific claim.

## Audit rule

For every cited key, create a block in `paper/reference_audit.md` headed exactly as:

```markdown
### `bibkey`
```

Fill in Google Scholar check, primary-source check, venue-quality reason, warning-list/MDPI check, and metadata consistency. The validation script is only a mechanical check and does not certify quality or truth.
