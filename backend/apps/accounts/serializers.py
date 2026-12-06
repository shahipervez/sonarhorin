from django.contrib.auth import password_validation
from django.db.models import Q
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)
    employer_status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "major", "university", "graduation_year", "cgpa", "skills", "linkedin", "github",
                  "track", "headline", "is_employer", "role", "employer_status", "date_joined"]
        read_only_fields = ["id", "email", "is_employer", "date_joined"]

    def get_employer_status(self, u):
        p = getattr(u, "employer_profile", None) if u.is_employer else None
        return p.status if p else None


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    # "seeker" (default) or "employer". Employers are verified by an admin before they can post jobs.
    account_type = serializers.ChoiceField(choices=["seeker", "employer"], required=False, default="seeker", write_only=True)
    company_name = serializers.CharField(required=False, allow_blank=True, max_length=140, write_only=True)
    designation = serializers.CharField(required=False, allow_blank=True, max_length=100, write_only=True)
    company_website = serializers.URLField(required=False, allow_blank=True, write_only=True)
    phone = serializers.CharField(required=True)
    email = serializers.EmailField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["email", "password", "full_name", "phone", "major", "university", "graduation_year", "cgpa", "skills", "linkedin", "github", "track",
                  "account_type", "company_name", "designation", "company_website"]
        extra_kwargs = {f: {"required": False} for f in ["email", "university", "graduation_year", "cgpa", "skills", "linkedin", "github", "track"]}

    def validate_phone(self, value):
        clean = value.replace(" ", "").replace("-", "").strip()
        if not clean:
            raise serializers.ValidationError("একটি সঠিক ফোন নম্বর দিন (Phone number is required).")
        # Check if phone already registered
        if User.objects.filter(Q(phone=clean) | Q(phone=value)).exists():
            raise serializers.ValidationError("এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি অ্যাকাউন্ট রয়েছে (An account with this phone already exists).")
        return value

    def validate_email(self, value):
        if not value:
            return ""
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def validate(self, attrs):
        if attrs.get("account_type") == "employer":
            from apps.console.models import SiteSettings
            if not SiteSettings.get().allow_employer_signup:
                raise serializers.ValidationError({"account_type": "Employer sign-up is closed right now — contact us."})
            if not (attrs.get("company_name") or "").strip():
                raise serializers.ValidationError({"company_name": "Add your company's name."})
            if not (attrs.get("email") or "").strip():
                raise serializers.ValidationError({"email": "Employers sign up with their work email."})
        phone = attrs.get("phone", "").strip()
        email = attrs.get("email", "").strip().lower()
        if not email and phone:
            clean = phone.replace(" ", "").replace("-", "").replace("+", "")
            attrs["email"] = f"{clean}@phone.sonarhorin.com"
        return attrs

    def create(self, data):
        kind = data.pop("account_type", "seeker")
        emp = {k: (data.pop(k, "") or "").strip() for k in ("company_name", "designation", "company_website")}
        user = User.objects.create_user(**data, is_employer=(kind == "employer"))
        if kind == "employer":
            from apps.console.models import EmployerProfile
            EmployerProfile.objects.create(user=user, **emp)
        return user


class EmailTokenSerializer(TokenObtainPairSerializer):
    """JWT login that accepts either Phone Number (for Users) or Gmail/Email (for Admin)."""

    def validate(self, attrs):
        raw_login = attrs.get(self.username_field, "").strip()

        # If it doesn't contain '@', treat it as a phone number
        if "@" not in raw_login:
            clean = raw_login.replace(" ", "").replace("-", "")
            variants = {clean, raw_login}
            if clean.startswith("+880"):
                variants.add("0" + clean[4:])
            elif clean.startswith("880"):
                variants.add("0" + clean[3:])
            elif clean.startswith("01"):
                variants.add("+880 " + clean[1:5] + " " + clean[5:])
                variants.add("+88" + clean)
                variants.add("+880" + clean[1:])

            # Match user by phone or generated phone-email
            user_by_phone = User.objects.filter(
                Q(phone__in=variants) |
                Q(phone__icontains=clean[-10:] if len(clean) >= 10 else clean) |
                Q(email=f"{clean.replace('+', '')}@phone.sonarhorin.com")
            ).first()

            if user_by_phone:
                attrs[self.username_field] = user_by_phone.email
            else:
                attrs[self.username_field] = raw_login.lower()
        else:
            attrs[self.username_field] = raw_login.lower()

        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data
