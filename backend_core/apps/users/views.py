from django.shortcuts import render
import random

# Create your views here.
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import (
    UserSerializer, CurrentUserSerializer, UserUpdateSerializer, ChangePasswordSerializer,
)
from .models import User, PhoneOTP

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = UserSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "message": "User registered successfully",
                "user": UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class SendOTPView(generics.GenericAPIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        phone_number = request.data.get('phone')
        if not phone_number:
            return Response({"error": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Generate a random 6-digit OTP
        otp = random.randint(100000, 999999)

        # Save the OTP to the database
        PhoneOTP.objects.update_or_create(
            phone=phone_number,
            defaults={'otp': otp}
        )

        # In a real application, you would send the OTP via an SMS gateway
        print(f"OTP for {phone_number} is: {otp}")

        return Response({"message": "OTP sent successfully"}, status=status.HTTP_200_OK)

class VerifyOTPView(generics.GenericAPIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        phone_number = request.data.get('phone')
        otp_from_user = request.data.get('otp')

        if not phone_number or not otp_from_user:
            return Response({"error": "Phone number and OTP are required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            phone_otp = PhoneOTP.objects.get(phone=phone_number)
        except PhoneOTP.DoesNotExist:
            return Response({"error": "No OTP found for this phone number"}, status=status.HTTP_400_BAD_REQUEST)

        if str(phone_otp.otp) == str(otp_from_user):
            # OTP is correct, you can now mark the user as verified or allow password reset
            phone_otp.delete() # OTP is used, so delete it
            return Response({"message": "OTP verified successfully"}, status=status.HTTP_200_OK)
        else:
            return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)


class CurrentUserView(APIView):
    """
    Returns the currently authenticated user's profile
    including their store/business information.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = CurrentUserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        result = CurrentUserSerializer(request.user).data
        return Response(result)


class ChangePasswordView(APIView):
    """
    Allows an authenticated user to change their own password.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user

        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {"detail": "Old password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        return Response({"detail": "Password updated successfully."}, status=status.HTTP_200_OK)