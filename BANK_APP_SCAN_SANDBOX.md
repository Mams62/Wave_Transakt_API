# Wave Transakt: native Scan to Pay

## What this branch does

Runs a test-only probe for merchant-presented NIBSS QR through Flutterwave v3. The provider creates the QR image; the payer scans it from a compatible bank app without a Wave account. The probe verifies the provider's status, amount, currency and order reference. It does not change Wave's internal QR, publish a guest checkout, route money into a Wave wallet, or enable payments.

```sh
python3 tools/bank_scan_sandbox.py self-test
# In an isolated environment with a Flutterwave test secret injected as
# WAVE_NQR_SANDBOX_KEY and NQR test access granted by the provider:
python3 tools/bank_scan_sandbox.py create 500 --out nqr-trial-1
python3 tools/bank_scan_sandbox.py verify nqr-trial-1/sandbox-order.json
```

Keep the key out of source, chat, browser clients and logs. After a timeout, look up the recorded reference before requesting another charge. The test mode probe never changes balances or releases a merchant order. Local fixture tests do not prove provider acceptance or scanner compatibility. Flutterwave documents account approval and dashboard enablement for NQR; confirm whether the merchant's test access can return a usable QR.

## OPay acceptance gate

An OPay checkout redirect is **not** the same as using OPay's own scanner. Do not ship an OPay label or promise a shared QR until the acquirer confirms coverage for the exact QR scheme and the OPay app shows the expected merchant and NGN amount on a provider-approved test. If OPay does not accept that NQR, obtain its native merchant QR product from OPay or an authorized acquirer and display it separately. In the UI, keep the current Wave-only QR as a separate action.

## App integration and rollout gates

1. Confirm merchant onboarding, settlement beneficiary and test credentials with the acquirer. This probe assumes merchant collections, not generic personal wallet top-ups.
2. Add a merchant-facing Bank app QR screen. Server assigns one provider reference to an authorized order, persists it before the request and recovers retries instead of opening another charge. Display provider-issued bytes and the verified expiry, merchant name and amount; do not encode a Wave URL as a bank QR.
3. Receive signed provider notifications and independently verify amount, currency, reference, merchant account, and terminal status. Deduplicate and apply once transactionally; keep external and internal payment paths from settling the same order twice. Reconcile late, duplicate and mismatched payments before fulfillment.
4. Test scanning and reconciliation in OPay and at least one other supported bank, without requesting Wave signup. Keep a browser/transfer alternative visibly separate. Leave real payments disabled until the acquirer and owner approve rollout.

References: [NIBSS NQR](https://nibss-plc.com.ng/nqr/), [Flutterwave NQR](https://developer.flutterwave.com/docs/collections-inflow/nibss-qr), [Flutterwave OPay redirect](https://developer.flutterwave.com/docs/collections-inflow/opay).
