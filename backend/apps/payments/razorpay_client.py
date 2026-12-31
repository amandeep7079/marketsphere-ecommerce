import hashlib
import hmac
import os
import uuid
import razorpay


def get_razorpay_key_id() -> str:
    return os.getenv("RAZORPAY_KEY_ID", "rzp_test_placeholder")


def get_razorpay_key_secret() -> str:
    return os.getenv("RAZORPAY_KEY_SECRET", "rzp_test_secret_placeholder")


def get_razorpay_webhook_secret() -> str:
    return os.getenv("RAZORPAY_WEBHOOK_SECRET", "rzp_webhook_secret_placeholder")


def create_razorpay_order(*, amount_paise: int, receipt: str, currency: str = "INR") -> dict:
    """Create a Razorpay Order server-side. Falls back to deterministic stub in test/placeholder mode."""
    key_id = get_razorpay_key_id()
    key_secret = get_razorpay_key_secret()
    if key_id.startswith("rzp_test_placeholder"):
        return {
            "id": f"order_{uuid.uuid4().hex[:14]}",
            "amount": amount_paise,
            "currency": currency,
            "receipt": receipt,
            "status": "created",
        }
    client = razorpay.Client(auth=(key_id, key_secret))
    return client.order.create({"amount": amount_paise, "currency": currency, "receipt": receipt, "payment_capture": 1})


def verify_checkout_signature(*, razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> bool:
    """Constant-time HMAC-SHA256 verification of Razorpay checkout payment signature."""
    secret = get_razorpay_key_secret().encode("utf-8")
    message = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
    expected = hmac.new(secret, message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, razorpay_signature or "")


def verify_webhook_signature(*, raw_body: bytes, signature: str) -> bool:
    """Constant-time HMAC-SHA256 verification of Razorpay webhook payload."""
    secret = get_razorpay_webhook_secret().encode("utf-8")
    expected = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
