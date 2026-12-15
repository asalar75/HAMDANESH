from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = "apps.audit"
    label = "audit"
    verbose_name = "Audit"

    def ready(self) -> None:
        from apps.common.contracts import audit as port

        from .services.sink import DbAuditSink

        port.set_sink(DbAuditSink())
