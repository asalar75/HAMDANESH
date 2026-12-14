from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import authentication, exceptions

from apps.common.exceptions import ApiError
from apps.identity.services import sessions, tokens


class BearerJWTAuthentication(authentication.BaseAuthentication):
    """``Authorization: Bearer <access JWT>``; the session row is checked on every request."""

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise exceptions.AuthenticationFailed()
        try:
            auth = sessions.authenticate_access_token(token.strip())
        except (tokens.InvalidAccessToken, sessions.InvalidSession) as exc:
            raise exceptions.AuthenticationFailed() from exc
        except sessions.AccountRestricted as exc:
            raise ApiError(
                "account_restricted", "دسترسی این حساب محدود شده است.", status_code=403
            ) from exc
        return auth.user, auth

    def authenticate_header(self, request):
        return "Bearer"


class BearerJWTScheme(OpenApiAuthenticationExtension):
    target_class = "apps.identity.api.authentication.BearerJWTAuthentication"
    name = "bearerAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
