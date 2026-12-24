
import time

import jwt
from mcp.server.auth.provider import AccessToken, TokenVerifier

from app.core.security import decode_access_token
from app.database.session import SessionLocal
from app.models import User


class TwiggyTokenVerifier(TokenVerifier):
    """Verify Twiggy Genie JWTs for MCP requests."""

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload = decode_access_token(token)

            user_id = int(payload["sub"])
            expires_at = int(payload["exp"])

            if expires_at <= int(time.time()):
                return None

            with SessionLocal() as db:
                user = db.get(User, user_id)

                if user is None:
                    return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=["twiggy:access"],
                expires_at=expires_at,
                subject=str(user_id),
                claims=payload,
            )

        except (
            jwt.InvalidTokenError,
            KeyError,
            TypeError,
            ValueError,
        ):
            return None
