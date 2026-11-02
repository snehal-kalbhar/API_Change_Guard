from flask import Flask
from flask_cors import CORS

from app.config import Config
from app.routes.health import health_bp
from app.routes.projects import projects_bp
from app.routes.specifications import specifications_bp
from app.routes.migration import migration_bp
from app.routes.dashboard import dashboard_bp


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    CORS(app)

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(projects_bp, url_prefix="/api")
    app.register_blueprint(specifications_bp, url_prefix="/api")
    app.register_blueprint(migration_bp, url_prefix="/api")
    app.register_blueprint(dashboard_bp, url_prefix="/api")

    return app
