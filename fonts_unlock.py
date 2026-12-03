#!/usr/bin/env python3
"""Menace Studio: unlock the licensed fonts.

The fonts sit in the public studio repo ENCRYPTED (fonts/<name>.enc), so they can't be used without the key.
The key is in the project instructions. Nothing is sent anywhere: the key is only used here, on this machine.

    python3 fonts_unlock.py KEY [folder_with_enc_files] [output_folder]
"""
import hashlib, hmac, os, sys

FONTS = ["AgencyFB-BoldCondensed.otf", "NeuePlak-CompBlack.ttf", "DharmaGothicM-ExBold.ttf",
         "DrukWideBold.ttf", "DrukWideMedium.ttf"]
MAGIC = b"MNCF1"


def keystream(key, nonce, n):
    out, i = bytearray(), 0
    while len(out) < n:
        out += hmac.new(key, nonce + i.to_bytes(8, "big"), hashlib.sha256).digest()
        i += 1
    return bytes(out[:n])


def unlock(blob, password):
    if not blob.startswith(MAGIC):
        raise ValueError("not a Menace font file")
    nonce, digest, body = blob[5:21], blob[21:53], blob[53:]
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), nonce, 50000)
    data = bytes(a ^ b for a, b in zip(body, keystream(key, nonce, len(body))))
    if hashlib.sha256(data).digest() != digest:
        raise ValueError("wrong key or damaged file")
    return data


def lock(data, password):
    nonce = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), nonce, 50000)
    body = bytes(a ^ b for a, b in zip(data, keystream(key, nonce, len(data))))
    return MAGIC + nonce + hashlib.sha256(data).digest() + body


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    pw = sys.argv[1]
    src = sys.argv[2] if len(sys.argv) > 2 else "."
    dst = sys.argv[3] if len(sys.argv) > 3 else "."
    ok = 0
    for f in FONTS:
        p = os.path.join(src, f + ".enc")
        if not os.path.exists(p):
            print(f"MISSING: {f}.enc"); continue
        try:
            open(os.path.join(dst, f), "wb").write(unlock(open(p, "rb").read(), pw))
            print(f"OK {f}"); ok += 1
        except ValueError as e:
            print(f"FAILED {f}: {e}")
    print(f"{ok}/{len(FONTS)} fonts ready")
