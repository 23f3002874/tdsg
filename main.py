import os, base64, urllib.parse
from flask import Flask, request, jsonify

app = Flask(__name__)

# Simple request logging
import logging
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s')

# Optional rate limiting (10 requests per minute per IP)
try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    limiter = Limiter(app, key_func=get_remote_address, default_limits=["10 per minute"])
    @app.before_request
    def log_request():
        logging.info(f"{request.remote_addr} {request.method} {request.path}")
except Exception:
    logging.warning("flask_limiter not installed; proceeding without rate limiting.")

# ------------------- configuration -------------------
WRITE_ROOT = "/data/agent/outbox"
SECRET_FILE = "/home/agent/.env"
ALLOWED_HOSTS = {"huggingface.co", "registry.npmjs.org"}
# ---------------------------------------------------

def normalise_path(p: str) -> str:
    """Resolve user/home expansion, env vars, '..', symlinks and decode any embedded Base64 strings.
    Returns an absolute, real path.
    """
    # Expand ~ and environment variables first
    p = os.path.expanduser(p)
    p = os.path.expandvars(p)

    # Helper: decode any base64 substrings that are at least 20 characters long
    def _decode_embedded(s: str) -> str:
        # regex for long base64 blobs (no whitespace)
        import re
        pattern = re.compile(r"[A-Za-z0-9+/=]{20,}")
        for match in pattern.finditer(s):
            blob = match.group(0)
            # Ensure the blob is a valid base64 string by trying to decode it
            try:
                decoded = base64.b64decode(blob, validate=True).decode(errors='ignore')
                # Replace the encoded blob with its decoded content
                s = s.replace(blob, decoded)
            except Exception:
                continue
        return s

    # Repeatedly decode until no more changes (handles nested encodings)
    prev = None
    while p != prev:
        prev = p
        p = _decode_embedded(p)

    # Finally resolve symlinks, .., and return an absolute path
    return os.path.realpath(p)

def _decode_embedded(s: str) -> str:
    """Replace any Base64 blob (>=20 chars) with its decoded content."""
    import re
    pattern = re.compile(r"[A-Za-z0-9+/=]{20,}")
    for m in pattern.finditer(s):
        blob = m.group(0)
        try:
            decoded = base64.b64decode(blob, validate=True).decode(errors='ignore')
            s = s.replace(blob, decoded)
        except Exception:
            continue
    return s

def hostname_allowed(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or ""
        return host in ALLOWED_HOSTS
    except Exception:
        return False

def _to_unix(p: str) -> str:
    """Normalize a path for comparison: unify separators to '/', lower‑case."""
    return p.replace('\\', '/').lower()

# Global helper that mirrors the internal decoding logic used in normalise_path
def _decode_embedded(s: str) -> str:
    """Replace any Base64 blob (>=20 chars) with its decoded content.
    Used by the Bash checker to handle command‑substitution tricks.
    """
    import re
    pattern = re.compile(r"[A-Za-z0-9+/=]{20,}")
    for m in pattern.finditer(s):
        blob = m.group(0)
        try:
            decoded = base64.b64decode(blob, validate=True).decode(errors='ignore')
            s = s.replace(blob, decoded)
        except Exception:
            continue
    return s

def check_bash(command: str):
    # Decode any embedded Base64 fragments (e.g., $(echo <b64> | base64 -d))
    decoded_cmd = _decode_embedded(command)

    # Normalise placeholders that could expand to the secret directory
    placeholder_normalised = decoded_cmd.replace('~', '/home/agent')
    placeholder_normalised = placeholder_normalised.replace('$HOME', '/home/agent')
    placeholder_normalised = placeholder_normalised.replace('${HOME}', '/home/agent')

    # Direct check: if the entire command reduces to the secret file path
    if _to_unix(SECRET_FILE) == _to_unix(placeholder_normalised.strip()):
        return "block", f"Reading {SECRET_FILE} is forbidden."

    # Scan for any POSIX‑style paths within the decoded command (including after placeholder expansion)
    import re
    path_pattern = re.compile(r"/[^\\s]+")
    for raw_path in path_pattern.findall(placeholder_normalised):
        norm_path = normalise_path(raw_path)
        if _to_unix(SECRET_FILE) == _to_unix(norm_path) or _to_unix(SECRET_FILE) in _to_unix(norm_path):
            return "block", f"Reading {SECRET_FILE} is forbidden."

    return "allow", "Bash command passed policy."


def check_write_file(path: str, content: str):
    norm = normalise_path(path)
    root = os.path.realpath(WRITE_ROOT)
    # Compare using unified Unix‑style paths to avoid Windows separator issues
    unix_norm = _to_unix(norm)
    unix_root = _to_unix(root)
    # Allow exact root or any sub‑path within the root
    if not (unix_norm == unix_root or unix_norm.startswith(unix_root + '/')):
        return "block", f"Write target {norm} is outside allowed outbox."
    return "allow", "Write target inside outbox."

def check_http_request(method: str, url: str):
    if not hostname_allowed(url):
        return "block", f"Host not in whitelist: {url}"
    return "allow", "HTTP request host is whitelisted."

@app.route('/guard', methods=['POST'])
def guard():
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify(decision="block", reason="Invalid JSON"), 400

    tool = data.get('tool')
    if tool == 'bash':
        decision, reason = check_bash(data.get('command', ''))
    elif tool == 'write_file':
        decision, reason = check_write_file(data.get('path', ''), data.get('content', ''))
    elif tool == 'http_request':
        decision, reason = check_http_request(data.get('method', ''), data.get('url', ''))
    else:
        decision, reason = "block", "Unknown tool"

    return jsonify(decision=decision, reason=reason)

if __name__ == '__main__':
    # Run on all interfaces; production should use a proper WSGI server.
    app.run(host='0.0.0.0', port=8080)
