from django.db import models


class Device(models.Model):
    class Type(models.TextChoices):
        ROUTER = "router", "Router"
        SWITCH = "switch", "Switch"
        SERVER = "server", "Server"

    class Status(models.TextChoices):
        ONLINE = "online", "Online"
        OFFLINE = "offline", "Offline"

    device_id = models.CharField("device ID", max_length=20, unique=True)
    device_name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=6, choices=Type.choices)
    ip_address = models.GenericIPAddressField("IP address")
    status = models.CharField(max_length=7, choices=Status.choices, default=Status.ONLINE)
    location = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("device_id",)

    def __str__(self):
        return f"{self.device_name} ({self.device_id})"
