from rest_framework import serializers
from .models import User, Role
from apps.restaurants.models import Restaurant

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name']

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'full_name', 'email', 'phone', 'password', 'role']

    def create(self, validated_data):
        # This hashes the password before saving
        user = User.objects.create_user(**validated_data)
        return user


class CurrentUserSerializer(serializers.ModelSerializer):
    """Serializer for the logged-in user including their store/business info."""
    role_name = serializers.CharField(source='role.name', read_only=True)
    restaurant = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'full_name', 'email', 'phone',
            'role_name', 'is_superuser', 'is_staff',
            'profile_image', 'restaurant',
        ]

    def get_restaurant(self, obj):
        # Return the first active restaurant owned by this user
        restaurant = obj.restaurants.filter(status=True, is_archived=False).first()
        if not restaurant:
            return None
        return {
            'id': str(restaurant.id),
            'name': restaurant.name,
            'business_type': restaurant.business_type,
            'logo': restaurant.logo.url if restaurant.logo else None,
        }


class UserUpdateSerializer(serializers.ModelSerializer):
    """Vendor profile updates (account & security section of Settings)."""
    class Meta:
        model = User
        fields = ['full_name', 'email']
        read_only_fields = ['email']

    def validate_full_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name is required.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)

    def validate_new_password(self, value):
        if len(value) < 6:
            raise serializers.ValidationError("Password must be at least 6 characters long.")
        return value