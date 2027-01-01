import os
import secrets
import qrcode


def generate_token():
    return secrets.token_urlsafe(32)


def generate_qr_code(token, delivery_id):

    folder = "static/qr_codes"

    os.makedirs(folder, exist_ok=True)

    filename = f"delivery_{delivery_id}.png"

    filepath = os.path.join(folder, filename)

    image = qrcode.make(token)

    image.save(filepath)

    return filename