
import os
import django
import json
import hmac
import hashlib
import requests

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from core.models import Payments

# Use existing test payment ID
payment = Payments.objects.get(id=1)

payload = {
    "event": "payment.captured",
    "payload": {
        "payment": {
            "entity": {
                "order_id": payment.razorpay_order_id,
                "id": "pay_test_webhook_001",
                "amount": int(payment.amount * 100),
                "currency": payment.currency
            }
        }
    }
}

body = json.dumps(payload, separators=(",", ":")).encode("utf-8")

signature = hmac.new(
    settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
    body,
    hashlib.sha256
).hexdigest()

url = "https://refinish-esquire-sapling.ngrok-free.dev/api/payments/webhook/"

response = requests.post(
    url,
    data=body,
    headers={
        "Content-Type": "application/json",
        "X-Razorpay-Signature": signature,
        "ngrok-skip-browser-warning": "true"
    },
    timeout=30
)

print("HTTP Status:", response.status_code)
print("Response:", response.text)

payment.refresh_from_db()
print("Payment status:", payment.status)
print("Payment ID:", payment.razorpay_payment_id)

