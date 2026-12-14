
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone

from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    Users,
    Courses,
    Modules,
    Lessons,
    LessonProgress,
    Quizzes,
    QuizQuestions,
    QuizOptions,
    QuizSubmissions,
    QuizSubmissionAnswers,
    DeviceTokens,
)

# ==========================================
# USER REGISTRATION
# ==========================================

class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = Users
        fields = [
            "id",
            "full_name",
            "email",
            "mobile_number",
            "password"
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        now = timezone.now()

        validated_data["password"] = make_password(
            validated_data["password"]
        )
        validated_data["role"] = "student"
        validated_data["is_verified"] = 0
        validated_data["is_active"] = 1
        validated_data["created_at"] = now
        validated_data["updated_at"] = now

        return Users.objects.create(**validated_data)


# ==========================================
# USER LOGIN
# ==========================================

class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            user = Users.objects.get(
                email=attrs["email"],
                is_active=1
            )
        except Users.DoesNotExist:
            raise serializers.ValidationError(
                {"error": "Invalid email or password"}
            )

        if not check_password(attrs["password"], user.password):
            raise serializers.ValidationError(
                {"error": "Invalid email or password"}
            )

        refresh = RefreshToken()
        refresh["user_id"] = user.id
        refresh["email"] = user.email
        refresh["role"] = user.role

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role
            }
        }


# ==========================================
# COURSE SERIALIZER
# ==========================================

class CourseSerializer(serializers.ModelSerializer):

    instructor_name = serializers.CharField(
        source="instructor.full_name",
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = Courses
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "thumbnail_url",
            "level",
            "is_free",
            "price",
            "currency",
            "instructor_name",
            "category_name"
        ]


# ==========================================
# LESSON SERIALIZER
# ==========================================

class LessonSerializer(serializers.ModelSerializer):

    class Meta:
        model = Lessons
        fields = [
            "id",
            "title",
            "content_type",
            "duration_seconds",
            "is_preview",
            "sort_order"
        ]


# ==========================================
# MODULE SERIALIZER
# ==========================================

class ModuleSerializer(serializers.ModelSerializer):

    lessons = LessonSerializer(
        many=True,
        read_only=True,
        source="lessons_set"
    )

    class Meta:
        model = Modules
        fields = [
            "id",
            "title",
            "description",
            "sort_order",
            "lessons"
        ]


# ==========================================
# COURSE CURRICULUM SERIALIZER
# ==========================================

class CourseCurriculumSerializer(serializers.ModelSerializer):

    modules = ModuleSerializer(
        many=True,
        read_only=True,
        source="modules_set"
    )

    quizzes = serializers.SerializerMethodField()

    class Meta:
        model = Courses
        fields = [
            "id",
            "title",
            "slug",
            "modules",
            "quizzes"
        ]

    def get_quizzes(self, obj):

        quizzes = Quizzes.objects.filter(
            course=obj,
            is_active=1
        ).order_by("id")

        return QuizSerializer(
            quizzes,
            many=True
        ).data


# ==========================================
# VIDEO PROGRESS SERIALIZER
# ==========================================

class LessonProgressSerializer(serializers.ModelSerializer):

    lesson_id = serializers.PrimaryKeyRelatedField(
        queryset=Lessons.objects.filter(is_active=1),
        source="lesson"
    )

    progress_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=0,
        max_value=100
    )

    last_position_seconds = serializers.IntegerField(min_value=0)

    device_type = serializers.ChoiceField(
        choices=["mobile", "tablet", "desktop", "other"]
    )

    class Meta:
        model = LessonProgress
        fields = [
            "id",
            "lesson_id",
            "progress_percentage",
            "last_position_seconds",
            "device_type",
            "is_completed",
            "last_accessed_at",
            "completed_at",
        ]

        read_only_fields = [
            "id",
            "is_completed",
            "last_accessed_at",
            "completed_at",
        ]


# ==========================================
# QUIZ SERIALIZERS
# ==========================================

class QuizOptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = QuizOptions
        fields = [
            "id",
            "option_text"
        ]


class QuizQuestionSerializer(serializers.ModelSerializer):

    options = serializers.SerializerMethodField()

    class Meta:
        model = QuizQuestions
        fields = [
            "id",
            "question_text",
            "marks",
            "options"
        ]

    def get_options(self, obj):

        options = QuizOptions.objects.filter(
            question=obj.id
        )

        return QuizOptionSerializer(
            options,
            many=True
        ).data


class QuizSerializer(serializers.ModelSerializer):

    questions = serializers.SerializerMethodField()

    class Meta:
        model = Quizzes
        fields = [
            "id",
            "title",
            "description",
            "total_marks",
            "passing_marks",
            "time_limit_minutes",
            "questions",
        ]

    def get_questions(self, obj):

        questions = QuizQuestions.objects.filter(
            quiz=obj.id,
            is_active=1
        ).order_by("sort_order")

        return QuizQuestionSerializer(
            questions,
            many=True
        ).data


# ==========================================
# DEVICE TOKEN SERIALIZER
# ==========================================

class DeviceTokenSerializer(serializers.ModelSerializer):

    class Meta:
        model = DeviceTokens
        fields = [
            "id",
            "device_token",
            "platform",
            "is_active",
        ]

        read_only_fields = [
            "id",
            "is_active"
        ]

    def validate_device_token(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Device token cannot be empty."
            )

        return value
