"""config.py — application configuration."""

import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
    JSON_SORT_KEYS = False
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"
