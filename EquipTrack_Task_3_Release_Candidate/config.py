import os
from datetime import timedelta


class CommonConfig:
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=20)


class DevelopmentConfig:
    SECRET_KEY = os.environ.get("EQUIPTRACK_SECRET_KEY", "equiptrack-development-key")
    SESSION_COOKIE_SECURE = False


class ProductionConfig:
    SECRET_KEY = os.environ.get("EQUIPTRACK_SECRET_KEY")
    SESSION_COOKIE_SECURE = True


def load_profile(app):
    profile = os.environ.get("EQUIPTRACK_PROFILE", "development").lower()
    app.config.from_object(ProductionConfig if profile == "production" else DevelopmentConfig)

    # Shared settings are applied last so every profile has the documented defaults.
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("EQUIPTRACK_SECRET_KEY", "equiptrack-local-fallback"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
        PERMANENT_SESSION_LIFETIME=CommonConfig.PERMANENT_SESSION_LIFETIME,
    )
    return profile
