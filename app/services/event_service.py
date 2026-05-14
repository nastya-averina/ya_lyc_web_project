from secrets import token_urlsafe
from app.models import Event


def make_public_token() -> str:
    token = token_urlsafe(18)
    while Event.query.filter_by(public_token=token).first():
        token = token_urlsafe(18)
    return token
