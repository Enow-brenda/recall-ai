"""Prints a new VAPID key pair for web push. Put the lines in .env, then restart.

    uv run python scripts/generateVapidKeys.py
"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def main() -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    privateNumber = key.private_numbers().private_value.to_bytes(32, "big")
    publicPoint = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    print(f"VAPID_PUBLIC_KEY={urlsafe(publicPoint)}")
    print(f"VAPID_PRIVATE_KEY={urlsafe(privateNumber)}")
    print("VAPID_SUBJECT=mailto:you@example.com")


if __name__ == "__main__":
    main()
