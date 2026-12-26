
from django.contrib.auth.models import User
from django.db import models


class Chat(models.Model):
    """One conversation per user. Only plain text is stored, never tool output."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    history = models.JSONField(default=list)      # [{"role": "user"|"assistant", "content": "..."}]
    seen = models.JSONField(default=list)         # dishes shown recently, so "the second one" works
    pending = models.JSONField(null=True, blank=True)  # {"id": confirmation id, "asked": bool}
    last_order_id = models.IntegerField(null=True, blank=True)