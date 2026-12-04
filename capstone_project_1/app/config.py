"""Local environment settings for authentication and browser access."""

import os
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import urlsplit

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / '.env')

JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY') or token_urlsafe(48)
if len(JWT_SECRET_KEY.encode()) < 32:
    raise ValueError('JWT_SECRET_KEY must be at least 32 bytes.')
JWT_ALGORITHM = 'HS256'
ACCESS_TOKEN_MINUTES = 30

cors_config = os.getenv('NETPULSE_CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
CORS_ORIGINS = tuple(dict.fromkeys(origin.strip() for origin in cors_config.split(',') if origin.strip()))
for origin in CORS_ORIGINS:
    parts = urlsplit(origin)
    if parts.scheme not in {'http', 'https'} or not parts.hostname or '*' in origin or (
        parts.path or parts.query or parts.fragment or parts.username is not None
    ):
        raise ValueError('NETPULSE_CORS_ORIGINS must contain explicit HTTP or HTTPS origins.')
