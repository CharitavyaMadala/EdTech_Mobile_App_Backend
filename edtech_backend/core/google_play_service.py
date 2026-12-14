
import hashlib
from pathlib import Path

from django.conf import settings
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

GOOGLE_PLAY_SCOPE = [
    "https://www.googleapis.com/auth/androidpublisher"
]

def get_google_play_client():
    credentials_file = settings.GOOGLE_PLAY_SERVICE_ACCOUNT_FILE

    if not credentials_file:
        raise ValueError("Google Play service account file is not configured.")

    credentials_path = Path(credentials_file)

    if not credentials_path.is_absolute():
        credentials_path = settings.BASE_DIR / credentials_path

    if not credentials_path.exists():
        raise ValueError("Google Play service account file was not found.")

    credentials = service_account.Credentials.from_service_account_file(
        str(credentials_path),
        scopes=GOOGLE_PLAY_SCOPE
    )

    return build(
        "androidpublisher",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )

def hash_purchase_token(purchase_token):
    return hashlib.sha256(
        purchase_token.encode("utf-8")
    ).hexdigest()

def verify_product_purchase(package_name, product_id, purchase_token):
    configured_package = settings.GOOGLE_PLAY_PACKAGE_NAME

    if not configured_package:
        raise ValueError("Google Play package name is not configured.")

    if package_name != configured_package:
        raise ValueError("Invalid Google Play package name.")

    if not product_id or not purchase_token:
        raise ValueError("Product ID and purchase token are required.")

    try:
        client = get_google_play_client()

        result = client.purchases().products().get(
            packageName=package_name,
            productId=product_id,
            token=purchase_token
        ).execute()

    except HttpError as error:
        raise ValueError(
            "Google Play purchase verification failed."
        ) from error

    if result.get("purchaseState") != 0:
        raise ValueError("Google Play purchase is not completed.")

    return {
        "product_id": product_id,
        "package_name": package_name,
        "purchase_token_hash": hash_purchase_token(purchase_token),
        "google_order_id": result.get("orderId"),
        "purchase_state": "purchased",
        "purchase_time_millis": result.get("purchaseTimeMillis"),
        "acknowledgement_state": result.get("acknowledgementState"),
    }


def acknowledge_product_purchase(package_name, product_id, purchase_token):

    try:
        client = get_google_play_client()

        client.purchases().products().acknowledge(
            packageName=package_name,
            productId=product_id,
            token=purchase_token,
            body={}
        ).execute()

        return True

    except HttpError as error:
        raise ValueError(
            "Google Play purchase acknowledgement failed."
        ) from error
