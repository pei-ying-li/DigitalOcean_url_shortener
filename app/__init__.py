from dotenv import load_dotenv

load_dotenv()  # loads .env before anything else

import redis as redis_lib
from flask import Flask

from .config import Config
from .extensions import db


def create_app(config_class=Config) -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)

    db.init_app(app)

    # Redis — optional; app works (slower) without it
    app.redis_client = None
    if app.config.get("REDIS_URL") or app.config.get("REDIS_HOST"):
        try:
            if app.config.get("REDIS_URL"):
                client = redis_lib.from_url(
                    app.config["REDIS_URL"],
                    socket_connect_timeout=2,
                    decode_responses=False,
                )
            else:
                client = redis_lib.Redis(
                    host=app.config["REDIS_HOST"],
                    port=app.config["REDIS_PORT"],
                    db=app.config.get("REDIS_DB", 0),
                    username=app.config.get("REDIS_USERNAME"),
                    password=app.config.get("REDIS_PASSWORD"),
                    ssl=app.config.get("REDIS_SSL", False),
                    socket_connect_timeout=2,
                    decode_responses=False,
                )
            client.ping()
            app.redis_client = client
            app.logger.info("Redis connected at %s:%s", app.config["REDIS_HOST"], app.config["REDIS_PORT"])
        except Exception as exc:
            app.logger.warning("Redis unavailable (%s) — running without cache", exc)

    from .routes.api import api_bp
    from .routes.frontend import frontend_bp

    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(frontend_bp)

    with app.app_context():
        db.create_all()

    return app
