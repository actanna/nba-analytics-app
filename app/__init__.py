from pathlib import Path

from flask import Flask

from app.routes import bp
from app.stats import format_stat


def create_app(config=None):
    app = Flask(__name__)
    app.config["DATA_DIR"] = Path(app.root_path).parent / "data"
    app.config.update(config or {})
    app.add_template_filter(format_stat, "stat")
    app.register_blueprint(bp)
    return app
