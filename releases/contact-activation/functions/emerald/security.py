import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timezone
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from .errors import Denied, Unavailable


def utcnow(): return datetime.now(timezone.utc)

def digest(value): return hashlib.sha256(value.encode()).hexdigest()

class SessionTokens:
    def __init__(self, secret):
        if not secret or len(secret)<32: raise Unavailable("Session signing secret required")
        self.signer=URLSafeTimedSerializer(secret,salt="emerald-session-v1")
    def issue(self):
        sid=secrets.token_urlsafe(32)
        return sid,self.signer.dumps(sid)
    def read(self, token):
        try:
            sid=self.signer.loads(token,max_age=86400)
            if not isinstance(sid,str) or len(sid)<32: raise Denied("Invalid session")
            return sid
        except (BadSignature,SignatureExpired): raise Denied("Expired or invalid session") from None

def owns(row, sid, now=None):
    now=now or utcnow()
    if not row or not hmac.compare_digest(str(row["session_hash"]),digest(sid)) or row["expires_at"]<=now:
        raise Denied("Request unavailable")
    return row

def check_csrf(expected, supplied):
    if not isinstance(supplied,str) or not expected or not hmac.compare_digest(expected,supplied):
        raise Denied("Invalid request token")

def event_log(logger, event, reference, **counts):
    # Deliberately accept only bounded operational fields, never exceptions/bodies/URLs.
    safe={k:v for k,v in counts.items() if k in {"count","duration_ms","attempt"} and type(v) is int}
    try: reference=str(uuid.UUID(str(reference)))
    except ValueError: reference='invalid-reference'
    logger.info("%s %s %s",event if event in {"failed","completed","cleanup","retry"} else "failed",str(reference)[:36],safe)
