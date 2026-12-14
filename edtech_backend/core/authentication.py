
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import Users

class UsersJWTAuthentication(BaseAuthentication):

    def authenticate(self, request):

        auth_header = request.headers.get("Authorization", "")

        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed(
                "Invalid authorization header."
            )

        raw_token = parts[1]

        try:
            token = AccessToken(raw_token)

            user_id = token.get("user_id")

            if not user_id:
                raise AuthenticationFailed(
                    "Token does not contain user_id."
                )

            user = Users.objects.get(
                id=user_id,
                is_active=1
            )

        except Users.DoesNotExist:
            raise AuthenticationFailed(
                "User not found.",
                code="user_not_found"
            )

        except (TokenError, ValueError):
            raise AuthenticationFailed(
                "Invalid or expired access token."
            )

        user.is_authenticated = True

        return (user, token)