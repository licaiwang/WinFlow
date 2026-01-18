class DB_Router:
    """
    A router to control all database operations on models in the
    analytics application.
    """
    route_app_labels = {'main', 'contenttypes'}

    def db_for_read(self, model, **hints):
        """Attempts to read analytics models go to main."""
        if model._meta.app_label in self.route_app_labels:
            return 'main'
        return 'default'

    def db_for_write(self, model, **hints):
        """Attempts to write analytics models go to main."""
        if model._meta.app_label in self.route_app_labels:
            return 'main'
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations if a model in the analytics app is involved."""
        if (
            obj1._meta.app_label in self.route_app_labels or
            obj2._meta.app_label in self.route_app_labels
        ):
           return True
        return 'default'

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == 'main':
            return db == 'main'
        # 让 contenttypes 在两个库都存在，方便 Admin 跨库识别
        if app_label == 'contenttypes':
            return True 
        return None