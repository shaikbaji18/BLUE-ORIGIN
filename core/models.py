from django.db import models

class SystemSetting(models.Model):
    """
    Key-value store for application settings (SMTP, Admin Emails, Durations).
    Includes high-performance in-memory cache to eliminate repeated DB lookups.
    """
    _cache = {}

    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['key']

    def __str__(self):
        return self.key

    @classmethod
    def get_value(cls, key, default=''):
        import time
        from core.security import is_sensitive_setting_key

        if not is_sensitive_setting_key(key) and not str(key or '').upper().startswith('SMTP_'):
            cached = cls._cache.get(key)
            if isinstance(cached, tuple) and (time.monotonic() - cached[1]) < 15.0:
                return cached[0]
        try:
            val = cls.objects.get(key=key).value
            if not is_sensitive_setting_key(key) and not str(key or '').upper().startswith('SMTP_'):
                cls._cache[key] = (val, time.monotonic())
            return val
        except Exception:
            return default

    @classmethod
    def set_value(cls, key, value, description=''):
        import time
        from core.security import is_sensitive_setting_key

        obj, _ = cls.objects.update_or_create(
            key=key,
            defaults={'value': str(value), 'description': description}
        )
        if not is_sensitive_setting_key(key) and not str(key or '').upper().startswith('SMTP_'):
            cls._cache[key] = (str(value), time.monotonic())
        else:
            cls._cache.pop(key, None)
        return obj

    @classmethod
    def clear_cache(cls):
        cls._cache.clear()
