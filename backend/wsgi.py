"""
WSGI entry point for Gunicorn and other WSGI servers.

Usage::

    gunicorn wsgi:app
    # or
    flask --app wsgi run
"""

import os

from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "production"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
