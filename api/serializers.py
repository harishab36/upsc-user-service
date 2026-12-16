from django.contrib.auth.hashers import make_password
from rest_framework import serializers

from .models import UpscUser


class UpscSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, max_length=128)

    class Meta:
        model = UpscUser
        fields = ['userId', 'username', 'password', 'email', 'createdAt', 'updatedAt']
        read_only_fields = ['userId', 'createdAt', 'updatedAt']

    def create(self, validated_data):
        validated_data['password'] = make_password(validated_data['password'])
        return super().create(validated_data)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
