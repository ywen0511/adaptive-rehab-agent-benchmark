# No-write reconciliation and diagnostic retry

The standard upload attempt failed at private `create_repo`, before returning any target
revision. Original receipt: `inputs_upload_receipt.json`; driver `UPLOAD_DRIVER_V1.py.txt`.
Read-only reconciliation again confirmed target absent, organization dataset list empty,
source private head unchanged and authenticated owner readable. Authentication uses the
official OAuth session; raw token/auth response was not emitted.

The original exception logger recorded only its class, insufficient to distinguish
permission, profile or endpoint failure. Permit ONE bounded attempt to create the same
absent private destination with improved HTTP-status and sanitized-server-message logging.
It has a new `_attempt2` receipt. If creation again fails, do not keep retrying or attempt
a public/paid route; preserve diagnosis and request the specific missing owner action.
