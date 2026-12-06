# Smile ID sandbox evaluation

Status: evaluation only; no provider activation or network calls. Existing Dojah configuration, original Android UI, database and payment restrictions remain unchanged.

## Preconditions

An authorized company administrator must complete provider onboarding, confirm sandbox-only entitlement, cost limits and compliance requirements, and arrange any future credentials through approved secret-management channels. The provider confirmed the company-domain email requirement on 2026-11-11. Ticket 4219 was closed on 2026-11-18. No access or approval is assumed.

Official reference: https://docs.usesmileid.com/ (sandbox uses test data; production uses real data). Product-specific availability and any charges must be confirmed independently by the administrator.

## Proposed architecture

Keep a separate provider adapter behind the existing registration readiness controls. Until authorization, review and approved sandbox credentials are confirmed, the proposed adapter remains absent from the running application; registration must remain fail-closed. No mock result may authorize account creation, mark an identity verified, unlock a wallet, or be accepted as a genuine provider callback.

## Offline acceptance cases

Use only invented scenario labels, not real identity numbers, names, contact details or biometric images. Test the UI state transitions for simulated success, rejection, pending review, timeout, missing configuration, malformed response and replay. All cases must remain non-authorizing and must never trigger payments or account creation. Confirm no outbound provider requests, no writes to the existing database, no production changes, and no logging of personal data or secrets. Keep the original customer UI intact.

## Release gates

Authorized administrator approval; explicit no-charge sandbox entitlement; isolated test data; provider-specific implementation and security review; authenticated response verification; negative tests; verified payment restrictions; separate approval before any deployment. This document is a plan, not an implemented or tested integration.
