# Preserved failed preflight and metadata-only correction

The first input publication stopped before file upload/commit because HF's server-side
README metadata validator requires `license_link` to be an HTTPS URI, not `README.md`.
Authenticated reconciliation confirmed head remained
`1e82e3dfe2dac41267d2103f3ac7d88bad0d1907`, containing only `.gitattributes`.
The original failed `inputs_receipt.json` is preserved; it is NOT verified or successful.

Fix: only the independently maintained input/run dataset cards use their own HTTPS
README URLs as license links. This does not change the stated restricted-use terms or
grant new data rights. The original selected delivery stays immutable. The new transfer
receipt records the card override, its source/hash and the actual uploaded inventory.
Every `reference/` payload and manifest remains byte-identical to the selected package.
Retry follows verified unchanged remote state, not a blind retry of an uncertain commit.
