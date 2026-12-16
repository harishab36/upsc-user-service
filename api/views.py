from django.contrib.auth.hashers import check_password
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import UpscUser
from .serializers import LoginSerializer, UpscSerializer


@api_view(['GET'])
def homeApi(request):
    return Response('User Home')


@api_view(['POST'])
def crudUser(request):
    serializer = UpscSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def findUser(request, id):
    user = get_object_or_404(UpscUser, userId=id)
    return Response(UpscSerializer(user).data)


@api_view(['GET'])
def findAllUsers(request):
    users = UpscUser.objects.all().order_by('id')
    return Response(UpscSerializer(users, many=True).data)


@api_view(['POST'])
def userLogin(request):
    creds = LoginSerializer(data=request.data)
    if not creds.is_valid():
        return Response(creds.errors, status=status.HTTP_400_BAD_REQUEST)

    user = UpscUser.objects.filter(username=creds.validated_data['username']).first()
    if user is None or not check_password(creds.validated_data['password'], user.password):
        return Response({'detail': 'Invalid username or password.'}, status=status.HTTP_401_UNAUTHORIZED)
    return Response(UpscSerializer(user).data)
