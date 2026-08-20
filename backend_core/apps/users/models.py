from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from apps.common.models import AppBaseModel
from django.conf import settings

# --- 1. ROLE MODEL ---
class Role(AppBaseModel):
    name = models.CharField(max_length=100, unique=True) # e.g., Customer, Restaurant Owner, Delivery Partner
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name

# --- 2. USER MANAGER ---
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email: 
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)

# --- 3. CUSTOM USER MODEL ---
class User(AbstractBaseUser, PermissionsMixin, AppBaseModel):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, unique=True)
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, related_name='users')
    profile_image = models.TextField(null=True, blank=True)
    status = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    
    # Internal Django fields
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name', 'phone']

    def __str__(self):
        return self.email

# --- 4. USER ADDRESSES ---
class UserAddress(AppBaseModel):
    ADDRESS_TYPES = (
        ('HOME', 'Home'),
        ('WORK', 'Work'),
        ('OTHER', 'Other'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=10, choices=ADDRESS_TYPES, default='HOME')
    address_line = models.TextField()
    landmark = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default="India")
    postal_code = models.CharField(max_length=20)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.full_name} - {self.address_type} ({self.city})"

# --- 5. DELIVERY PARTNER PROFILE ---
class DeliveryPartner(AppBaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='delivery_profile')
    vehicle_type = models.CharField(max_length=50) # e.g., Bike, Scooter, Cycle
    vehicle_number = models.CharField(max_length=20)
    license_number = models.CharField(max_length=50, unique=True)
    availability_status = models.BooleanField(default=True) # Online/Offline
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    current_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    current_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    def __str__(self):
        return f"Driver: {self.user.full_name} ({self.vehicle_number})"

# --- 6. PHONE OTP MODEL ---
class PhoneOTP(AppBaseModel):
    phone = models.CharField(max_length=20, unique=True)
    otp = models.CharField(max_length=6)
    
    def __str__(self):
        return f"{self.phone} - {self.otp}"
