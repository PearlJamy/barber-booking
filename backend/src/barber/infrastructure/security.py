import base64
import hashlib
import hmac
import secrets

from itsdangerous import BadSignature, URLSafeTimedSerializer

_N, _R, _P = 2**14, 8, 1
_KEY_LEN = 64


class ScryptHasher:
    """Password hashes as `scrypt$n$r$p$salt$hash` (stdlib only, memory-hard)."""

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=_KEY_LEN)
        parts = [str(_N), str(_R), str(_P), _b64(salt), _b64(digest)]
        return "$".join(["scrypt", *parts])

    def verify(self, password: str, hashed: str) -> bool:
        try:
            _, n, r, p, salt, digest = hashed.split("$")
            expected = base64.b64decode(digest)
            actual = hashlib.scrypt(
                password.encode(),
                salt=base64.b64decode(salt),
                n=int(n),
                r=int(r),
                p=int(p),
                dklen=len(expected),
            )
        except ValueError:
            return False
        return hmac.compare_digest(actual, expected)


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


class SessionSigner:
    """Signed, expiring cookie values carrying a subject id."""

    def __init__(self, secret: str, purpose: str, max_age_s: int) -> None:
        self._serializer = URLSafeTimedSerializer(secret, salt=purpose)
        self._max_age = max_age_s

    @property
    def max_age(self) -> int:
        return self._max_age

    def sign(self, subject: int) -> str:
        return self._serializer.dumps(subject)

    def read(self, token: str | None) -> int | None:
        if not token:
            return None
        try:
            value = self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:
            return None
        return value if isinstance(value, int) else None
