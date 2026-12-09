"""
app.py — Smart Energy Monitoring
Entry point: creates the Flask app, registers all API blueprints and
page routes, and initializes the SQLite database on first run.

Run:
    python app.py
Then open http://127.0.0.1:5000
"""

from flask import Flask, render_template

from config import Config
from database.db import init_db

from backend.machine_routes import machine_bp
from backend.energy_routes import energy_bp
from backend.alert_routes import alert_bp
from backend.analytics_routes import analytics_bp
from backend.report_routes import report_bp
from backend.settings_routes import settings_bp
from backend.code_explorer_routes import code_bp


def create_app():
    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static",
    )
    app.config.from_object(Config)

    app.register_blueprint(machine_bp)
    app.register_blueprint(energy_bp)
    app.register_blueprint(alert_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(code_bp)

    PAGES = {
        "/": ("dashboard.html", "dashboard"),
        "/machines": ("machines.html", "machines"),
        "/analytics": ("analytics.html", "analytics"),
        "/alerts": ("alerts.html", "alerts"),
        "/reports": ("reports.html", "reports"),
        "/simulation": ("simulation.html", "simulation"),
        "/api-docs": ("api_docs.html", "api"),
        "/source-code": ("code_explorer.html", "code"),
        "/settings": ("settings.html", "settings"),
    }

    def make_view(template, active):
        def view():
            return render_template(template, active=active)
        return view

    for route, (template, active) in PAGES.items():
        app.add_url_rule(
            route, endpoint=template, view_func=make_view(template, active)
        )

    @app.errorhandler(404)
    def not_found(e):
        return render_template("dashboard.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    init_db(seed=True)
    app.run(debug=True, host="127.0.0.1", port=5000)
