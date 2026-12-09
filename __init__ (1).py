from . import admin, auth, health, students


def register_blueprints(app):
    for module in (health, auth, students, admin):
        app.register_blueprint(module.bp)
