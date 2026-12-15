#!/usr/bin/env python3
"""Wave Transakt sandbox probe for a merchant-presented NIBSS QR.

No Wave login for the payer. This is not an Android UI or a settlement engine.
Run "self-test" without credentials or network. In provider test mode, show
the returned image on a second screen and use a supported test bank scanner.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
import uuid

BASE = "https://api.flutterwave.com/v3"
TEST_EMAIL = "wave-qr-sandbox@example.com"
REF = re.compile(r"wave-nqr-test-[0-9a-f]{32}\Z")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def provider_request(path, payload=None):
    key = os.environ.get("WAVE_NQR_SANDBOX_KEY", "")
    if not re.fullmatch(r"FLWSECK_TEST-[A-Za-z0-9_-]+", key):
        raise ValueError("Set WAVE_NQR_SANDBOX_KEY to a Flutterwave test secret. Live keys are rejected.")
    request = Request(BASE + path, data=None if payload is None else json.dumps(payload).encode(),
                      headers={"Authorization": "Bearer " + key, "Accept": "application/json",
                               "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=12) as response:
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise ValueError("Provider response exceeds size limit.")
            return json.loads(raw)
    except HTTPError as exc:
        raise ValueError(f"Provider returned HTTP {exc.code}. Check test-mode NQR eligibility.") from None
    except (URLError, TimeoutError):
        raise ValueError("Provider request did not complete. Verify the reference before retrying.") from None


def validate_order(order):
    if (not isinstance(order, dict)
        or not isinstance(order.get("reference"), str)
        or not REF.fullmatch(order["reference"])
        or type(order.get("amount")) is not int
        or not 1 <= order["amount"] <= 10000
        or order.get("currency") != "NGN"
        or type(order.get("created_at")) is not int):
        raise ValueError("Invalid sandbox order.")


def checked_data(response, order):
    validate_order(order)
    if not isinstance(response, dict) or response.get("status") != "success":
        raise ValueError("Provider did not confirm the request.")
    data = response.get("data")
    if (not isinstance(data, dict)
        or data.get("tx_ref") != order["reference"]
        or data.get("currency") != "NGN"
        or type(data.get("amount")) not in (int, float)
        or data["amount"] != order["amount"]):
        raise ValueError("Provider amount, currency or reference did not match the order.")
    return data


def issue_qr(order, request=provider_request):
    validate_order(order)
    if time.time() - order["created_at"] > 60:
        raise ValueError("Use a newly created order.")
    data = checked_data(request("/charges?type=qr", {
        "amount": order["amount"], "email": TEST_EMAIL, "tx_ref": order["reference"],
        "currency": "NGN", "is_nqr": "1",
    }), order)
    if data.get("status") != "pending":
        raise ValueError("Provider did not return a pending scan-to-pay charge.")
    try:
        image = data["meta"]["authorization"]["qr_image"]
        mime, encoded = image.split(",", 1)
        decoded = base64.b64decode(encoded, validate=True)
    except (KeyError, ValueError, AttributeError, TypeError):
        raise ValueError("Provider did not return a valid QR image.") from None
    if mime == "data:image/png;base64" and decoded.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", decoded
    if mime in {"data:image/jpeg;base64", "data:image/jpg;base64"} and decoded.startswith(b"\xff\xd8\xff"):
        return "jpg", decoded
    raise ValueError("Provider QR must be a PNG or JPEG image.")


def verify(order, request=provider_request):
    validate_order(order)
    data = checked_data(request("/transactions/verify_by_reference?" + urlencode({
        "tx_ref": order["reference"]
    })), order)
    status = data.get("status")
    if status not in {"successful", "pending", "failed", "cancelled"}:
        raise ValueError("Unexpected provider transaction status.")
    return "sandbox_payment_verified" if status == "successful" else status


def self_test():
    now = int(time.time())
    order = dict(reference="wave-nqr-test-" + "f" * 32, amount=500, currency="NGN", created_at=now)
    image = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nfixture").decode()
    data = dict(tx_ref=order["reference"], amount=500, currency="NGN", status="pending",
                meta={"authorization": {"qr_image": image}})
    def mock(path, body=None):
        if body is not None:
            assert path == "/charges?type=qr" and body == {
                "amount": 500, "email": TEST_EMAIL, "tx_ref": order["reference"],
                "currency": "NGN", "is_nqr": "1",
            }
        else:
            assert path.startswith("/transactions/verify_by_reference?tx_ref=wave-nqr-test-")
        return dict(status="success", data=data.copy())
    assert issue_qr(order, mock)[0] == "png"
    assert verify(order, mock) == "pending"
    data["status"] = "successful"
    assert verify(order, mock) == "sandbox_payment_verified"
    def must_fail(fn):
        try:
            fn()
        except ValueError:
            return
        raise AssertionError("Expected rejection")
    for field, bad in [("amount", 499), ("currency", "USD"), ("tx_ref", "different")]:
        saved = data[field]
        data[field] = bad
        must_fail(lambda: verify(order, mock))
        data[field] = saved
    data["status"] = "pending"
    data["meta"]["authorization"]["qr_image"] = "data:image/svg+xml;base64,PHN2Zz4="
    must_fail(lambda: issue_qr(order, mock))
    must_fail(lambda: issue_qr(dict(order, created_at=now - 120), mock))
    must_fail(lambda: verify(dict(order, reference="live-order"), mock))
    old = os.environ.get("WAVE_NQR_SANDBOX_KEY")
    try:
        os.environ["WAVE_NQR_SANDBOX_KEY"] = "FLWSECK-pretend-live"
        must_fail(lambda: provider_request("/charges?type=qr", {}))
    finally:
        if old is None:
            os.environ.pop("WAVE_NQR_SANDBOX_KEY", None)
        else:
            os.environ["WAVE_NQR_SANDBOX_KEY"] = old
    print("Passed: NQR creation, verification, mismatch rejection, image validation, stale orders, live-key guard.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("self-test")
    create = commands.add_parser("create")
    create.add_argument("amount", type=int, help="Sandbox amount in whole NGN")
    create.add_argument("--out", type=Path, required=True, help="New local directory")
    status = commands.add_parser("verify")
    status.add_argument("order", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "self-test":
            self_test()
        elif args.command == "create":
            order = dict(reference="wave-nqr-test-" + uuid.uuid4().hex, amount=args.amount,
                         currency="NGN", created_at=int(time.time()))
            validate_order(order)
            args.out.mkdir(mode=0o700)
            (args.out / "sandbox-order.json").write_text(json.dumps(order) + "\n")
            ext, image = issue_qr(order)
            (args.out / ("scan-with-supported-bank." + ext)).write_bytes(image)
            print("NQR sandbox image saved. No payment verified yet.")
        else:
            order = json.loads(args.order.read_text())
            print(verify(order))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Sandbox probe stopped: {exc}\n")


if __name__ == "__main__":
    main()
