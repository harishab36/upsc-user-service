import uuid

from django.db import models


class BaseModel(models.Model):
    createdAt = models.DateTimeField(auto_now_add=True)
    updatedAt = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


def generateUserId():
    return f"USER-{uuid.uuid4().hex[:12].upper()}"


class UpscUser(BaseModel):
    userId = models.CharField(max_length=200, unique=True, default=generateUserId, editable=False)
    username = models.CharField(unique=True, max_length=200)
    # Stores a Django password hash (Argon2), never the raw password.
    password = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
