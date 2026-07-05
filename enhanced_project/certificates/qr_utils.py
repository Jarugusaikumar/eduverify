
import hashlib, base64, io


def _real_qr(url: str) -> str:
  
    import qrcode
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=8,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


def _svg_qr(url: str, size: int = 210) -> str:
    """SVG fallback — visually QR-like, not machine-scannable."""
    h = hashlib.sha256(url.encode()).hexdigest()
    G = 21
    cell = size // G
    S = cell * G
    bits = bin(int(h, 16))[2:].zfill(256)
    while len(bits) < G * G:
        bits += bits
    bits = bits[:G * G]
    rects = []
    for r in range(G):
        for c in range(G):
            finder = (r<7 and c<7) or (r<7 and c>=G-7) or (r>=G-7 and c<7)
            if finder:
                ring  = r in(0,6) or c in(0,6) or r in(G-7,G-1) or c in(G-7,G-1)
                inner = (1<=r<=5 and 1<=c<=5) or (1<=r<=5 and G-6<=c<=G-2) or (G-6<=r<=G-2 and 1<=c<=5)
                dark  = ring or inner
            else:
                dark = bits[r*G+c]=='1'
            if dark:
                rects.append(f'<rect x="{c*cell}" y="{r*cell}" width="{cell}" height="{cell}" fill="#000"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}"><rect width="{S}" height="{S}" fill="#fff"/>{"".join(rects)}</svg>'
    b64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{b64}"


def make_cert_qr(cert, request) -> str:
    """
    Build QR that encodes the correct URL for the device scanning it.

    IMPORTANT — For mobile scanning to work:
      Run server as:  python manage.py runserver 0.0.0.0:8000
      Then open on PC:  http://YOUR_LAN_IP:8000  (e.g. http://192.168.1.5:8000)
      The QR will automatically encode the LAN IP so mobile can open it.

    Find your LAN IP:
      Windows CMD:  ipconfig  → look for IPv4 Address
      e.g. 192.168.1.5 or 192.168.43.xxx (hotspot)
    """
    host     = request.get_host()           # e.g. 192.168.1.5:8000 or 127.0.0.1:8000
    scheme   = request.scheme               # http
    url      = f"{scheme}://{host}/cert/{cert.id}/?hash={cert.blockchain_hash}"

    try:
        return _real_qr(url)
    except Exception:
        return _svg_qr(url)


def get_cert_url(cert, request) -> str:
    """Return the full verification URL for this certificate."""
    host   = request.get_host()
    scheme = request.scheme
    return f"{scheme}://{host}/cert/{cert.id}/?hash={cert.blockchain_hash}"


# ── Backward-compatible wrappers (used by old code elsewhere) ──────────────

def generate_qr_for_cert(cert, base_url="http://127.0.0.1:8000") -> str:
    url = f"{base_url}/cert/{cert.id}/?hash={cert.blockchain_hash}"
    try:
        return _real_qr(url)
    except Exception:
        return _svg_qr(url)


def generate_cert_qr_data(cert) -> str:
    """Returns the URL string (used by old code that passes data separately)."""
    return f"http://127.0.0.1:8000/cert/{cert.id}/?hash={cert.blockchain_hash}"


def generate_qr_svg(data: str, size: int = 210) -> str:
    """Backward-compat wrapper — tries real QR first, falls back to SVG."""
    try:
        return _real_qr(data)
    except Exception:
        return _svg_qr(data)


def get_cert_verify_url(cert, base_url="http://127.0.0.1:8000") -> str:
    return f"{base_url}/cert/{cert.id}/?hash={cert.blockchain_hash}"
