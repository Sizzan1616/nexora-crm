import os
from flask import Flask, render_template
from config import config_by_name
from app.extensions import db, migrate, login_manager, csrf, limiter


def create_app(config_name=None):
    """Application factory for NEXORA CRM - AI-Powered Business Management Platform."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Initialize Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Setup Login Manager User Loader
    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.customers import customers_bp
    from app.routes.leads import leads_bp
    from app.routes.followups import followups_bp
    from app.routes.products import products_bp
    from app.routes.sales import sales_bp
    from app.routes.invoices import invoices_bp
    from app.routes.support import support_bp
    from app.routes.reports import reports_bp
    from app.routes.admin import admin_bp
    from app.routes.email_marketing import email_marketing_bp
    from app.routes.subscription import subscription_bp
    from app.routes.health import health_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(leads_bp)
    app.register_blueprint(followups_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(invoices_bp)
    app.register_blueprint(support_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(email_marketing_bp)
    app.register_blueprint(subscription_bp)
    app.register_blueprint(health_bp)

    # Custom Jinja Filters
    @app.template_filter("currency_inr")
    def currency_inr(value):
        try:
            val = float(value or 0)
            return f"₹{val:,.2f}"
        except (ValueError, TypeError):
            return "₹0.00"

    @app.template_filter("datetime_format")
    def datetime_format(value, fmt="%d %b %Y, %I:%M %p"):
        if not value:
            return ""
        return value.strftime(fmt)

    @app.template_filter("date_format")
    def date_format(value, fmt="%d %b %Y"):
        if not value:
            return ""
        return value.strftime(fmt)

    # Error Handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app
