import json
RCA = {
 "probable_root_cause": "Commit bb20eda (shipped in v1.4.0) changed coupons.get_coupon() to return None for unknown or expired codes, but compute_total() still passes the result straight to apply_discount(), which subscripts it; requests with the expired coupon SUMMER23 therefore crash with TypeError and return HTTP 500.",
 "observed_evidence": [
  {"evidence_id": "TRACE-1", "observation": "TypeError: 'NoneType' object is not subscriptable at app/pricing.py:17 in apply_discount(), called from compute_total() line 26."},
  {"evidence_id": "LOG-2", "observation": "The incident signature is new (not seen before v1.4.0), and every sample failing request uses coupon=SUMMER23."},
  {"evidence_id": "COMMIT-bb20eda", "observation": "get_coupon() now returns None for unknown or expired codes, and SUMMER23 is valid only until 2023-08-31."},
  {"evidence_id": "DEPLOY-1", "observation": "v1.4.0, containing bb20eda, was the last deployment before the errors began."},
  {"evidence_id": "CODE-2", "observation": "compute_total() calls apply_discount(subtotal, coupon) without checking whether coupon is None."}
 ],
 "inferences": [
  {"statement": "Every request with an expired or unknown coupon reaches apply_discount() with coupon=None and fails; valid coupons are unaffected.", "based_on": ["COMMIT-bb20eda", "CODE-1", "CODE-2", "TRACE-1"]},
  {"statement": "Commit 4d48aea is not the cause: it ran in production before v1.4.0 without this error.", "based_on": ["COMMIT-4d48aea", "DEPLOY-2"]},
  {"statement": "The inventory cache-miss warnings are pre-existing background noise and unrelated.", "based_on": ["LOG-1"]}
 ],
 "affected_service": "orders-service",
 "affected_files": ["app/pricing.py", "app/main.py"],
 "suspected_commit": "bb20eda",
 "confidence": 0.93,
 "confidence_rationale": "The stack trace, the diff of bb20eda (new None return), the expired SUMMER23 entry and the timing of the v1.4.0 deployment all point to the same change.",
 "remediation": "In compute_total(), raise a dedicated InvalidCoupon error when get_coupon() returns None, and translate it in the API into an HTTP 400 response telling the customer the coupon is invalid or expired; add a regression test for an expired coupon.",
 "alternative_hypotheses": ["A data problem in the coupon table (e.g. a wrong expiry date for SUMMER23), which would still need the None check."]
}
PATCH = {
 "summary": "Reject unknown or expired coupons with HTTP 400 instead of crashing",
 "rationale": "get_coupon() returns None for unknown or expired codes since bb20eda. compute_total() now raises InvalidCoupon in that case, and the endpoint maps it to a 400 client error, so customers get a clear message and valid coupons behave exactly as before.",
 "edits": [
  {"path": "app/pricing.py", "search": "GST_RATE = 0.18\n", "replace": "GST_RATE = 0.18\n\n\nclass InvalidCoupon(ValueError):\n    \"\"\"The coupon code is unknown or has expired.\"\"\"\n"},
  {"path": "app/pricing.py", "search": "        coupon = coupons.get_coupon(coupon_code)\n        discount = apply_discount(subtotal, coupon)\n", "replace": "        coupon = coupons.get_coupon(coupon_code)\n        if coupon is None:\n            raise InvalidCoupon(f\"Coupon {coupon_code.upper()} is invalid or expired\")\n        discount = apply_discount(subtotal, coupon)\n"},
  {"path": "app/main.py", "search": "    order = _order_or_404(order_id)\n    return pricing.compute_total(order, coupon)\n", "replace": "    order = _order_or_404(order_id)\n    try:\n        return pricing.compute_total(order, coupon)\n    except pricing.InvalidCoupon as exc:\n        raise HTTPException(status_code=400, detail=str(exc))\n"}
 ],
 "new_test_files": [
  {"path": "tests/test_aion_expired_coupon.py", "content": "from fastapi.testclient import TestClient\n\nfrom app.main import app\n\nclient = TestClient(app)\n\n\ndef test_expired_coupon_is_rejected_with_400():\n    r = client.get(\"/orders/1004/total\", params={\"coupon\": \"SUMMER23\"})\n    assert r.status_code == 400\n    assert \"invalid or expired\" in r.json()[\"detail\"]\n\n\ndef test_valid_coupon_still_works():\n    r = client.get(\"/orders/1002/total\", params={\"coupon\": \"WELCOME10\"})\n    assert r.status_code == 200\n    assert r.json()[\"discount\"] == 500.00\n"}
 ],
 "risk_notes": "Requests with unknown or expired coupons now receive 400 instead of 500; requests without a coupon or with a valid coupon are unchanged."
}
import sys
out = json.dumps(RCA if sys.argv[1] == "rca" else PATCH)
print(out.replace("bb20eda", sys.argv[2]).replace("4d48aea", sys.argv[3]))
