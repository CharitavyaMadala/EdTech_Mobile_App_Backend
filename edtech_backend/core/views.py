from django.utils import timezone
from django.db import transaction
from django.conf import settings
from django.shortcuts import render

import json
import hmac

import razorpay
import hashlib
import time
import os
import tempfile
import uuid

from urllib.parse import urlencode

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.generics import ListAPIView, RetrieveAPIView

from .authentication import UsersJWTAuthentication
from .bunny_service import upload_video_to_bunny

from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    CourseSerializer,
    CourseCurriculumSerializer,
    LessonProgressSerializer,
    QuizSerializer,
    DeviceTokenSerializer,
)
from .models import (
    Courses,
    LessonProgress,
    Quizzes,
    QuizQuestions,
    QuizOptions,
    QuizSubmissions,
    QuizSubmissionAnswers,
    Lessons,
    Enrollments,
    DeviceTokens,
    Certificates,
    Payments,
    GooglePlayPurchases,
    GooglePlayProductMappings,
)

from .google_play_service import (
    verify_product_purchase,
    hash_purchase_token,
    acknowledge_product_purchase,
)

# ==========================================
# CERTIFICATE PDF GENERATION FUNCTION
# ==========================================

def generate_certificate_pdf(certificate):

    certificate_folder = os.path.join(
        settings.MEDIA_ROOT,
        "certificates"
    )

    os.makedirs(certificate_folder, exist_ok=True)

    filename = f"certificate_{certificate.id}.pdf"

    file_path = os.path.join(
        certificate_folder,
        filename
    )

    page_width, page_height = landscape(A4)

    pdf = canvas.Canvas(
        file_path,
        pagesize=landscape(A4)
    )

    # Certificate border
    pdf.setStrokeColor(HexColor("#1E3A8A"))
    pdf.setLineWidth(4)

    pdf.rect(
        30,
        30,
        page_width - 60,
        page_height - 60
    )

    # Certificate title
    pdf.setFillColor(HexColor("#1E3A8A"))
    pdf.setFont("Helvetica-Bold", 30)

    pdf.drawCentredString(
        page_width / 2,
        page_height - 120,
        "CERTIFICATE OF COMPLETION"
    )

    # Description
    pdf.setFillColor(HexColor("#222222"))
    pdf.setFont("Helvetica", 16)

    pdf.drawCentredString(
        page_width / 2,
        page_height - 190,
        "This certificate is proudly presented to"
    )

    # Student name
    pdf.setFont("Helvetica-Bold", 26)

    pdf.drawCentredString(
        page_width / 2,
        page_height - 240,
        certificate.student.full_name
    )

    # Completion text
    pdf.setFont("Helvetica", 16)

    pdf.drawCentredString(
        page_width / 2,
        page_height - 290,
        "For successfully completing the course"
    )

    # Course name
    pdf.setFont("Helvetica-Bold", 22)

    pdf.drawCentredString(
        page_width / 2,
        page_height - 330,
        certificate.course.title
    )

    # Certificate number
    pdf.setFont("Helvetica", 10)

    pdf.drawString(
        65,
        90,
        f"Certificate Number: {certificate.certificate_number}"
    )

    # Verification code
    pdf.drawString(
        65,
        70,
        f"Verification Code: {certificate.verification_code}"
    )

    # Issued date
    pdf.drawRightString(
        page_width - 65,
        90,
        f"Issued Date: {certificate.issued_at.strftime('%d-%m-%Y')}"
    )

    pdf.save()

    relative_path = f"certificates/{filename}"

    return (
        f"{settings.MEDIA_URL.rstrip('/')}/{relative_path}"
    )

# ==========================================
# REGISTRATION API
# ==========================================

class RegisterAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():

            serializer.save()

            return Response(
                {
                    "message": "Registration successful",
                    "user": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

# ==========================================
# LOGIN API
# ==========================================

class LoginAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LoginSerializer(data=request.data)

        if serializer.is_valid():

            return Response(
                {
                    "message": "Login successful",
                    "data": serializer.validated_data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

# ==========================================
# COURSE LIST API
# ==========================================

class CourseListAPIView(ListAPIView):

    permission_classes = [AllowAny]
    serializer_class = CourseSerializer

    queryset = Courses.objects.filter(
        status="published",
        is_active=1
    ).select_related(
        "instructor",
        "category"
    )

# ==========================================
# COURSE DETAIL API
# ==========================================

class CourseDetailAPIView(RetrieveAPIView):

    permission_classes = [AllowAny]
    serializer_class = CourseSerializer
    lookup_field = "slug"

    queryset = Courses.objects.filter(
        status="published",
        is_active=1
    ).select_related(
        "instructor",
        "category"
    )

# ==========================================
# COURSE CURRICULUM API
# ==========================================

class CourseCurriculumAPIView(RetrieveAPIView):

    permission_classes = [AllowAny]
    serializer_class = CourseCurriculumSerializer
    lookup_field = "slug"

    queryset = Courses.objects.filter(
        status="published",
        is_active=1
    ).prefetch_related(
        "modules_set__lessons_set"
    )

# ==========================================
# VIDEO PROGRESS API
# ==========================================

class VideoProgressAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        if request.user.role != "student":

            return Response(
                {"error": "Only students can update video progress."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = LessonProgressSerializer(data=request.data)

        if serializer.is_valid():

            now = timezone.now()
            data = serializer.validated_data

            lesson = data["lesson"]
            percentage = data["progress_percentage"]
            completed = percentage >= 100

            course = lesson.module.course

            with transaction.atomic():

                progress, created = LessonProgress.objects.get_or_create(
                    student=request.user,
                    lesson=lesson,
                    defaults={
                        "progress_percentage": percentage,
                        "last_position_seconds": data["last_position_seconds"],
                        "device_type": data["device_type"],
                        "is_completed": int(completed),
                        "last_accessed_at": now,
                        "completed_at": now if completed else None,
                        "created_at": now,
                        "updated_at": now,
                    }
                )

                if not created:

                    progress.progress_percentage = percentage
                    progress.last_position_seconds = data["last_position_seconds"]
                    progress.device_type = data["device_type"]
                    progress.is_completed = int(completed)
                    progress.last_accessed_at = now
                    progress.completed_at = now if completed else None
                    progress.updated_at = now

                    progress.save()

                total_lessons = Lessons.objects.filter(
                    module__course=course,
                    module__is_active=1,
                    is_active=1
                ).count()

                completed_lessons = LessonProgress.objects.filter(
                    student=request.user,
                    lesson__module__course=course,
                    lesson__module__is_active=1,
                    lesson__is_active=1,
                    is_completed=1
                ).count()

                if total_lessons > 0:

                    course_percentage = round(
                        (completed_lessons / total_lessons) * 100,
                        2
                    )

                else:
                    course_percentage = 0

                enrollment = Enrollments.objects.filter(
                    student=request.user,
                    course=course,
                    status__in=["active", "completed"]
                ).first()

                if enrollment:

                    enrollment.progress_percentage = course_percentage
                    enrollment.updated_at = now

                    enrollment.save(
                        update_fields=[
                            "progress_percentage",
                            "updated_at"
                        ]
                    )

            return Response(
                {
                    "message": "Video progress saved successfully.",
                    "lesson_id": lesson.id,
                    "progress_percentage": progress.progress_percentage,
                    "is_completed": bool(progress.is_completed),
                    "course_progress_percentage": course_percentage,
                    "completed_lessons": completed_lessons,
                    "total_lessons": total_lessons
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

# ==========================================
# QUIZ DETAIL API
# ==========================================

class QuizDetailAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, quiz_id):

        quiz = Quizzes.objects.filter(
            id=quiz_id,
            is_active=1
        ).first()

        if not quiz:

            return Response(
                {"error": "Quiz not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = QuizSerializer(quiz)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

# ==========================================
# QUIZ SUBMISSION API
# ==========================================

class QuizSubmissionAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, quiz_id):

        if request.user.role != "student":

            return Response(
                {"error": "Only students can submit quizzes."},
                status=status.HTTP_403_FORBIDDEN
            )

        quiz = Quizzes.objects.filter(
            id=quiz_id,
            is_active=1
        ).first()

        if not quiz:

            return Response(
                {"error": "Quiz not found or inactive."},
                status=status.HTTP_404_NOT_FOUND
            )

        answers = request.data.get("answers")

        if not isinstance(answers, list) or not answers:

            return Response(
                {"error": "Please provide answers as a non-empty list."},
                status=status.HTTP_400_BAD_REQUEST
            )

        questions = list(
            QuizQuestions.objects.filter(
                quiz=quiz,
                is_active=1
            )
        )

        if not questions:

            return Response(
                {"error": "This quiz has no active questions."},
                status=status.HTTP_400_BAD_REQUEST
            )

        question_map = {
            question.id: question
            for question in questions
        }

        if len(answers) != len(questions):

            return Response(
                {"error": "Please answer all quiz questions."},
                status=status.HTTP_400_BAD_REQUEST
            )

        submitted_ids = []
        validated_answers = []

        for answer in answers:

            if not isinstance(answer, dict):

                return Response(
                    {
                        "error": (
                            "Each answer must contain "
                            "question_id and option_id."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            question_id = answer.get("question_id")
            option_id = answer.get("option_id")

            if question_id is None or option_id is None:

                return Response(
                    {"error": "question_id and option_id are required."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:

                question_id = int(question_id)
                option_id = int(option_id)

            except (TypeError, ValueError):

                return Response(
                    {"error": "Question and option IDs must be numbers."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            question = question_map.get(question_id)

            if not question or question_id in submitted_ids:

                return Response(
                    {"error": "Invalid or duplicate question."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            option = QuizOptions.objects.filter(
                id=option_id,
                question=question
            ).first()

            if not option:

                return Response(
                    {"error": "Invalid option for the selected question."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            submitted_ids.append(question_id)
            validated_answers.append((question, option))

        if set(submitted_ids) != set(question_map.keys()):

            return Response(
                {"error": "Please answer every active question."},
                status=status.HTTP_400_BAD_REQUEST
            )

        attempt_count = QuizSubmissions.objects.filter(
            quiz=quiz,
            student=request.user
        ).count()

        if attempt_count >= quiz.max_attempts:

            return Response(
                {"error": "Maximum quiz attempts reached."},
                status=status.HTTP_400_BAD_REQUEST
            )

        score = sum(
            question.marks if option.is_correct else 0
            for question, option in validated_answers
        )

        total_marks = sum(
            question.marks
            for question in questions
        )

        passed = score >= quiz.passing_marks
        now = timezone.now()

        with transaction.atomic():

            submission = QuizSubmissions.objects.create(
                quiz=quiz,
                student=request.user,
                attempt_number=attempt_count + 1,
                score=score,
                total_marks=total_marks,
                is_passed=int(passed),
                started_at=now,
                submitted_at=now
            )

            for question, option in validated_answers:

                QuizSubmissionAnswers.objects.create(
                    submission=submission,
                    question=question,
                    selected_option=option,
                    is_correct=int(bool(option.is_correct)),
                    marks_awarded=(
                        question.marks if option.is_correct else 0
                    )
                )

        return Response(
            {
                "message": "Quiz submitted successfully.",
                "submission_id": submission.id,
                "attempt_number": submission.attempt_number,
                "score": str(score),
                "total_marks": str(total_marks),
                "is_passed": bool(passed)
            },
            status=status.HTTP_201_CREATED
        )

# ==========================================
# BUNNY VIDEO UPLOAD API
# ==========================================

class BunnyVideoUploadAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        if request.user.role != "instructor":

            return Response(
                {"error": "Only instructors can upload videos."},
                status=status.HTTP_403_FORBIDDEN
            )

        title = request.data.get("title")
        video_file = request.FILES.get("video")

        if not title or not video_file:

            return Response(
                {"error": "Title and video file are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        temp_path = None

        try:

            with tempfile.NamedTemporaryFile(delete=False) as temp_file:

                for chunk in video_file.chunks():
                    temp_file.write(chunk)

                temp_path = temp_file.name

            result = upload_video_to_bunny(
                title,
                temp_path
            )

            return Response(
                {
                    "message": "Video uploaded successfully.",
                    "video_id": result["video_id"],
                    "video_url": result["video_url"]
                },
                status=status.HTTP_201_CREATED
            )

        except Exception:

            return Response(
                {
                    "error": (
                        "Video upload failed. "
                        "Check Bunny credentials and connection."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY
            )

        finally:

            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

# ==========================================
# BUNNY SECURE VIDEO PLAYBACK API
# ==========================================

class BunnyVideoPlaybackAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, lesson_id):

        try:

            lesson = Lessons.objects.get(
                id=lesson_id,
                is_active=1
            )

            course = lesson.module.course

            is_preview = bool(lesson.is_preview)
            is_instructor = course.instructor_id == request.user.id

            is_enrolled = Enrollments.objects.filter(
                student=request.user,
                course=course,
                status__in=["active", "completed"]
            ).exists()

            is_free_course = (
                course.is_free == 1
                or course.price <= 0
                )
            if not (
                is_preview
                or is_instructor
                or is_enrolled
                or is_free_course
                ):

                return Response(
                    {
                        "error": (
                            "You are not authorized to watch this video."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            if not lesson.content_url:

                return Response(
                    {"error": "Video URL not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

            video_id = lesson.content_url.rstrip("/").split("/")[-2]

            library_id = settings.BUNNY_LIBRARY_ID
            security_key = settings.BUNNY_TOKEN_AUTH_KEY

            if not library_id or not security_key:

                return Response(
                    {"error": "Bunny configuration is missing."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            expires = int(time.time()) + 3600

            token_string = (
                f"{security_key}{video_id}{expires}"
            )

            token = hashlib.sha256(
                token_string.encode("utf-8")
            ).hexdigest()

            query_string = urlencode(
                {
                    "token": token,
                    "expires": expires
                }
            )

            embed_url = (
                f"https://player.mediadelivery.net/embed/"
                f"{library_id}/{video_id}?{query_string}"
            )

            return Response(
                {
                    "lesson_id": lesson.id,
                    "lesson_title": lesson.title,
                    "video_id": video_id,
                    "embed_url": embed_url,
                    "expires": expires
                },
                status=status.HTTP_200_OK
            )

        except Lessons.DoesNotExist:

            return Response(
                {"error": "Lesson not found."},
                status=status.HTTP_404_NOT_FOUND
            )

# ==========================================
# DEVICE TOKEN API
# ==========================================

class DeviceTokenAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = DeviceTokenSerializer(data=request.data)

        if serializer.is_valid():

            token = serializer.validated_data["device_token"]
            platform = serializer.validated_data["platform"]
            now = timezone.now()

            device = DeviceTokens.objects.filter(
                device_token=token
            ).first()

            if device:

                device.user = request.user
                device.platform = platform
                device.is_active = True
                device.updated_at = now

                device.save()

            else:

                device = serializer.save(
                    user=request.user,
                    created_at=now,
                    updated_at=now
                )

            return Response(
                {
                    "message": "Device token registered successfully.",
                    "device_id": device.id,
                    "platform": device.platform,
                    "is_active": device.is_active
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

# ==========================================
# CERTIFICATE GENERATION API WITH PDF
# ==========================================

class CertificateAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, slug):

        if request.user.role != "student":

            return Response(
                {"error": "Only students can generate certificates."},
                status=status.HTTP_403_FORBIDDEN
            )

        course = Courses.objects.filter(
            slug=slug,
            status="published",
            is_active=1
        ).first()

        if not course:

            return Response(
                {"error": "Course not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        enrollment = Enrollments.objects.filter(
            student=request.user,
            course=course
        ).first()

        if not enrollment:

            return Response(
                {"error": "You are not enrolled in this course."},
                status=status.HTTP_403_FORBIDDEN
            )

        # CHECK EXISTING CERTIFICATE
        existing_certificate = Certificates.objects.filter(
            enrollment=enrollment
        ).first()

        if existing_certificate:

            # GENERATE PDF IF IT DOES NOT EXIST
            if not existing_certificate.certificate_url:

                try:

                    pdf_url = generate_certificate_pdf(
                        existing_certificate
                    )

                    existing_certificate.certificate_url = pdf_url

                    existing_certificate.save(
                        update_fields=["certificate_url"]
                    )

                except Exception:

                    return Response(
                        {
                            "error": (
                                "Certificate PDF generation failed."
                            )
                        },
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )

            return Response(
                {
                    "message": "Certificate already generated.",
                    "certificate_id": existing_certificate.id,
                    "certificate_number": existing_certificate.certificate_number,
                    "verification_code": existing_certificate.verification_code,
                    "certificate_url": existing_certificate.certificate_url,
                    "issued_at": existing_certificate.issued_at,
                    "status": existing_certificate.status
                },
                status=status.HTTP_200_OK
            )

        if enrollment.status not in ["active", "completed"]:

            return Response(
                {"error": "Your enrollment is not active."},
                status=status.HTTP_403_FORBIDDEN
            )

        # CHECK ALL ACTIVE QUIZZES ARE PASSED
        active_quizzes = Quizzes.objects.filter(
            course=course,
            is_active=1
        )

        required_quiz_ids = set(
            active_quizzes.values_list(
                "id",
                flat=True
            )
        )

        passed_quiz_ids = set(
            QuizSubmissions.objects.filter(
                student=request.user,
                quiz__in=active_quizzes,
                is_passed=1
            ).values_list(
                "quiz_id",
                flat=True
            ).distinct()
        )

        pending_quiz_ids = (
            required_quiz_ids - passed_quiz_ids
        )

        if pending_quiz_ids:

            return Response(
                {
                    "error": (
                        "Pass all active course quizzes "
                        "before generating your certificate."
                    ),
                    "pending_quiz_ids": list(pending_quiz_ids)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # CHECK ALL ACTIVE LESSONS ARE COMPLETED
        active_lessons = Lessons.objects.filter(
            module__course=course,
            module__is_active=1,
            is_active=1
        )

        total_lessons = active_lessons.count()

        if total_lessons == 0:

            return Response(
                {"error": "This course has no active lessons."},
                status=status.HTTP_400_BAD_REQUEST
            )

        completed_lessons = LessonProgress.objects.filter(
            student=request.user,
            lesson__module__course=course,
            lesson__module__is_active=1,
            lesson__is_active=1,
            is_completed=1
        ).count()

        remaining_lessons = (
            total_lessons - completed_lessons
        )

        if remaining_lessons > 0:

            return Response(
                {
                    "error": (
                        "Complete all course lessons "
                        "before generating your certificate."
                    ),
                    "total_lessons": total_lessons,
                    "completed_lessons": completed_lessons,
                    "remaining_lessons": remaining_lessons
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # CREATE CERTIFICATE DATABASE RECORD
        now = timezone.now()

        with transaction.atomic():

            enrollment.status = "completed"
            enrollment.progress_percentage = 100
            enrollment.completed_at = now
            enrollment.updated_at = now

            enrollment.save()

            certificate_number = (
                f"CERT-{course.id}-{request.user.id}-"
                f"{uuid.uuid4().hex[:12].upper()}"
            )

            verification_code = uuid.uuid4().hex.upper()

            certificate = Certificates.objects.create(
                student=request.user,
                course=course,
                enrollment=enrollment,
                certificate_number=certificate_number,
                verification_code=verification_code,
                certificate_url=None,
                issued_at=now,
                status="issued",
                created_at=now
            )

        # GENERATE PDF FILE
        try:

            pdf_url = generate_certificate_pdf(certificate)

            certificate.certificate_url = pdf_url

            certificate.save(
                update_fields=["certificate_url"]
            )

        except Exception:

            return Response(
                {
                    "error": (
                        "Certificate record was created, "
                        "but PDF generation failed. "
                        "Please retry the request."
                    ),
                    "certificate_id": certificate.id
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {
                "message": "Certificate generated successfully.",
                "certificate_id": certificate.id,
                "certificate_number": certificate.certificate_number,
                "verification_code": certificate.verification_code,
                "certificate_url": certificate.certificate_url,
                "issued_at": certificate.issued_at,
                "status": certificate.status
            },
            status=status.HTTP_201_CREATED
        )


# ==========================================
# CERTIFICATE VERIFICATION API
# ==========================================

class CertificateVerificationAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, verification_code):

        certificate = Certificates.objects.filter(
            verification_code=verification_code,
            status="issued"
        ).select_related(
            "student",
            "course"
        ).first()

        if not certificate:
            return Response(
                {
                    "valid": False,
                    "message": "Invalid or revoked certificate."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "valid": True,
                "message": "Certificate is valid.",
                "certificate_number": certificate.certificate_number,
                "student_name": certificate.student.full_name,
                "course_name": certificate.course.title,
                "issued_at": certificate.issued_at,
                "certificate_url": certificate.certificate_url,
                "status": certificate.status
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# FREE COURSE ENROLLMENT API
# ==========================================

class FreeCourseEnrollmentAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        if request.user.role != "student":
            return Response(
                {"error": "Only students can enroll in courses."},
                status=status.HTTP_403_FORBIDDEN
            )

        course_id = request.data.get("course_id")

        try:
            course_id = int(course_id)
        except (TypeError, ValueError):
            return Response(
                {"error": "A valid course_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        course = Courses.objects.filter(
            id=course_id,
            status="published",
            is_active=1
        ).first()

        if not course:
            return Response(
                {"error": "Course not found or unavailable."},
                status=status.HTTP_404_NOT_FOUND
            )

        if course.is_free != 1 and course.price > 0:
            return Response(
                {"error": "This is a paid course. Payment is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        now = timezone.now()

        with transaction.atomic():

            enrollment, created = Enrollments.objects.get_or_create(
                student=request.user,
                course=course,
                defaults={
                    "enrollment_date": now,
                    "status": "active",
                    "progress_percentage": 0,
                    "completed_at": None,
                    "created_at": now,
                    "updated_at": now
                }
            )

            if not created and enrollment.status != "completed":
                enrollment.status = "active"
                enrollment.updated_at = now
                enrollment.save(
                    update_fields=["status", "updated_at"]
                )

        return Response(
            {
                "message": (
                    "Free course enrollment successful."
                    if created
                    else "You are already enrolled in this course."
                ),
                "enrollment_id": enrollment.id,
                "course_id": course.id,
                "course_title": course.title,
                "enrollment_status": enrollment.status,
                "created": created
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        )

# ==========================================
# RAZORPAY CREATE PAYMENT ORDER API
# ==========================================

class CreatePaymentOrderAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        # Only students can create payment orders
        if request.user.role != "student":
            return Response(
                {"error": "Only students can make payments."},
                status=status.HTTP_403_FORBIDDEN
            )

        course_id = request.data.get("course_id")

        if not course_id:
            return Response(
                {"error": "course_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Find an active, published course
        course = Courses.objects.filter(
            id=course_id,
            is_active=1,
            status="published"
        ).first()

        if not course:
            return Response(
                {"error": "Course not found or not available."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Free courses do not need payment
        if course.is_free == 1 or course.price <= 0:
            return Response(
                {"error": "This course does not require payment."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check Razorpay configuration
        if (
            not settings.RAZORPAY_KEY_ID
            or not settings.RAZORPAY_KEY_SECRET
        ):
            return Response(
                {"error": "Razorpay keys are not configured."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        try:
            client = razorpay.Client(
                auth=(
                    settings.RAZORPAY_KEY_ID,
                    settings.RAZORPAY_KEY_SECRET
                )
            )

            # Convert rupees to paise
            amount_paise = int(course.price * 100)

            currency = (
                course.currency or settings.RAZORPAY_CURRENCY
            )

            receipt = (
                f"c{course.id}s{request.user.id}"
                f"{uuid.uuid4().hex[:8]}"
            )

            # Create Razorpay order
            order = client.order.create({
                "amount": amount_paise,
                "currency": currency,
                "receipt": receipt,
                "notes": {
                    "course_id": str(course.id),
                    "student_id": str(request.user.id)
                }
            })

            # Save order in MySQL
            Payments.objects.create(
                student=request.user,
                course=course,
                amount=course.price,
                currency=currency,
                razorpay_order_id=order["id"],
                status="created"
            )

            return Response(
                {
                    "message": "Payment order created successfully.",
                    "order_id": order["id"],
                    "amount": amount_paise,
                    "currency": currency,
                    "key_id": settings.RAZORPAY_KEY_ID,
                    "course_id": course.id,
                    "course_title": course.title
                },
                status=status.HTTP_201_CREATED
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to create payment order. "
                        "Please check Razorpay configuration and try again."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY
            )


# ==========================================
# RAZORPAY PAYMENT VERIFICATION API
# ==========================================

class VerifyPaymentAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        if request.user.role != "student":
            return Response(
                {"error": "Only students can verify payments."},
                status=status.HTTP_403_FORBIDDEN
            )

        order_id = request.data.get("razorpay_order_id")
        payment_id = request.data.get("razorpay_payment_id")
        signature = request.data.get("razorpay_signature")

        if not order_id or not payment_id or not signature:
            return Response(
                {"error": "Order ID, payment ID and signature are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment_record = Payments.objects.filter(
            razorpay_order_id=order_id,
            student=request.user
        ).first()

        if not payment_record:
            return Response(
                {"error": "Payment order not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if payment_record.status == "paid":
            return Response(
                {"message": "Payment already verified."},
                status=status.HTTP_200_OK
            )

        if payment_record.status != "created":
            return Response(
                {"error": "Payment order cannot be verified."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            client = razorpay.Client(
                auth=(
                    settings.RAZORPAY_KEY_ID,
                    settings.RAZORPAY_KEY_SECRET
                )
            )

            # Verify payment signature
            client.utility.verify_payment_signature({
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature
            })

            # Fetch payment details from Razorpay
            razorpay_payment = client.payment.fetch(payment_id)

            expected_amount = int(payment_record.amount * 100)

            if razorpay_payment.get("order_id") != order_id:
                return Response(
                    {"error": "Payment order ID mismatch."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if razorpay_payment.get("amount") != expected_amount:
                return Response(
                    {"error": "Payment amount mismatch."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if razorpay_payment.get("currency") != payment_record.currency:
                return Response(
                    {"error": "Payment currency mismatch."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if razorpay_payment.get("status") != "captured":
                return Response(
                    {"error": "Payment has not been captured yet."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            now = timezone.now()

            with transaction.atomic():

                locked_payment = Payments.objects.select_for_update().get(
                    id=payment_record.id
                )

                if locked_payment.status == "paid":
                    return Response(
                        {"message": "Payment already verified."},
                        status=status.HTTP_200_OK
                    )

                locked_payment.razorpay_payment_id = payment_id
                locked_payment.razorpay_signature = signature
                locked_payment.status = "paid"
                locked_payment.updated_at = now

                locked_payment.save(
                    update_fields=[
                        "razorpay_payment_id",
                        "razorpay_signature",
                        "status",
                        "updated_at"
                    ]
                )

                enrollment, created = Enrollments.objects.get_or_create(
                    student=request.user,
                    course=locked_payment.course,
                    defaults={
                        "enrollment_date": now,
                        "status": "active",
                        "progress_percentage": 0,
                        "completed_at": None,
                        "created_at": now,
                        "updated_at": now
                    }
                )

                if not created and enrollment.status != "completed":
                    enrollment.status = "active"
                    enrollment.updated_at = now
                    enrollment.save(
                        update_fields=["status", "updated_at"]
                    )

            return Response(
                {
                    "message": "Payment verified successfully.",
                    "payment_id": payment_id,
                    "course_id": payment_record.course_id,
                    "course_title": payment_record.course.title,
                    "enrollment_status": enrollment.status
                },
                status=status.HTTP_200_OK
            )

        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"error": "Invalid Razorpay payment signature."},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:
            return Response(
                {"error": "Payment verification failed. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY
            )

# Razorpay Test Checkout Page

def payment_test_page(request):
    return render(request, "payment_test.html")


# ==========================================
# RAZORPAY WEBHOOK API
# ==========================================

class RazorpayWebhookAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        webhook_secret = getattr(
            settings,
            "RAZORPAY_WEBHOOK_SECRET",
            ""
        )

        if not webhook_secret:
            return Response(
                {"error": "Webhook secret is not configured."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        signature = request.headers.get(
            "X-Razorpay-Signature",
            ""
        )

        if not signature:
            return Response(
                {"error": "Webhook signature is missing."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verify Razorpay webhook signature
        expected_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            request.body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            signature
        ):
            return Response(
                {"error": "Invalid webhook signature."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Read webhook payload
        try:
            payload = json.loads(request.body)

        except (ValueError, UnicodeDecodeError):
            return Response(
                {"error": "Invalid webhook payload."},
                status=status.HTTP_400_BAD_REQUEST
            )

        event = payload.get("event")

        # Process successful captured payments only
        if event != "payment.captured":
            return Response(
                {"message": "Event ignored."},
                status=status.HTTP_200_OK
            )

        payment_entity = (
            payload.get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )

        order_id = payment_entity.get("order_id")
        payment_id = payment_entity.get("id")
        amount = payment_entity.get("amount")
        currency = payment_entity.get("currency")

        if (
            not order_id
            or not payment_id
            or amount is None
            or not currency
        ):
            return Response(
                {"error": "Payment details are incomplete."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            with transaction.atomic():

                payment_record = Payments.objects.select_for_update().filter(
                    razorpay_order_id=order_id
                ).first()

                if not payment_record:
                    return Response(
                        {"message": "Payment order not found."},
                        status=status.HTTP_200_OK
                    )

                expected_amount = int(
                    payment_record.amount * 100
                )

                if (
                    amount != expected_amount
                    or currency != payment_record.currency
                ):
                    return Response(
                        {"error": "Payment amount or currency mismatch."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Avoid duplicate webhook processing
                if payment_record.status == "paid":

                    # Same payment is safe to acknowledge
                    if payment_record.razorpay_payment_id == payment_id:
                        return Response(
                            {"message": "Payment already processed."},
                            status=status.HTTP_200_OK
                        )

                    return Response(
                        {"error": "Different payment already recorded for this order."},
                        status=status.HTTP_409_CONFLICT
                    )

                if payment_record.status != "created":
                    return Response(
                        {"message": "Payment cannot be processed."},
                        status=status.HTTP_200_OK
                    )

                now = timezone.now()

                payment_record.razorpay_payment_id = payment_id
                payment_record.status = "paid"
                payment_record.updated_at = now

                payment_record.save(
                    update_fields=[
                        "razorpay_payment_id",
                        "status",
                        "updated_at"
                    ]
                )

                # Enroll student after successful payment
                enrollment, created = Enrollments.objects.get_or_create(
                    student=payment_record.student,
                    course=payment_record.course,
                    defaults={
                        "enrollment_date": now,
                        "status": "active",
                        "progress_percentage": 0,
                        "completed_at": None,
                        "created_at": now,
                        "updated_at": now
                    }
                )

                if not created and enrollment.status != "completed":

                    enrollment.status = "active"
                    enrollment.updated_at = now

                    enrollment.save(
                        update_fields=[
                            "status",
                            "updated_at"
                        ]
                    )

            return Response(
                {
                    "message": "Webhook processed successfully.",
                    "payment_id": payment_id,
                    "enrollment_status": enrollment.status
                },
                status=status.HTTP_200_OK
            )

        except Exception:
            return Response(
                {"error": "Webhook processing failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==========================================
# GOOGLE PLAY BILLING PURCHASE VERIFICATION API
# ==========================================


# ==========================================
# GOOGLE PLAY BILLING PURCHASE VERIFICATION API
# ==========================================

class GooglePlayPurchaseAPIView(APIView):

    authentication_classes = [UsersJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):

        # Only students can purchase courses
        if request.user.role != "student":
            return Response(
                {"error": "Only students can purchase courses."},
                status=status.HTTP_403_FORBIDDEN
            )

        product_id = request.data.get("product_id")
        purchase_token = request.data.get("purchase_token")

        # Validate required fields
        if not product_id or not purchase_token:
            return Response(
                {
                    "error": (
                        "product_id and purchase_token are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Use package name configured on the server
        package_name = settings.GOOGLE_PLAY_PACKAGE_NAME

        if not package_name:
            return Response(
                {
                    "error": (
                        "Google Play package name is not configured."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        # Find active Google Play product mapping
        mapping = GooglePlayProductMappings.objects.filter(
            product_id=product_id,
            package_name=package_name,
            is_active=True
        ).select_related("course").first()

        if not mapping:
            return Response(
                {"error": "Invalid or inactive Google Play product."},
                status=status.HTTP_400_BAD_REQUEST
            )

        course = mapping.course

        # Reject free courses
        if course.is_free == 1 or course.price <= 0:
            return Response(
                {"error": "This course does not require payment."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Hash purchase token for secure storage
        token_hash = hash_purchase_token(purchase_token)

        # Check whether purchase token was already used
        existing_purchase = GooglePlayPurchases.objects.filter(
            purchase_token_hash=token_hash
        ).first()

        if existing_purchase:

            if (
                existing_purchase.student_id == request.user.id
                and existing_purchase.course_id == course.id
                and existing_purchase.purchase_state == "purchased"
            ):
                return Response(
                    {
                        "message": "Purchase already processed.",
                        "course_id": course.id,
                        "enrollment_status": "active",
                        "acknowledged": existing_purchase.acknowledged
                    },
                    status=status.HTTP_200_OK
                )

            return Response(
                {
                    "error": (
                        "This purchase token has already been used."
                    )
                },
                status=status.HTTP_409_CONFLICT
            )

        # Verify purchase directly with Google Play
        try:

            verification = verify_product_purchase(
                package_name,
                product_id,
                purchase_token
            )

        except ValueError as error:

            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:

            return Response(
                {
                    "error": (
                        "Google Play verification service is unavailable."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY
            )

        # Confirm verified purchase details
        if (
            verification.get("product_id") != product_id
            or verification.get("package_name") != package_name
            or verification.get("purchase_state") != "purchased"
        ):
            return Response(
                {"error": "Google Play purchase details are invalid."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check Google Play acknowledgement state
        acknowledgement_state = verification.get(
            "acknowledgement_state"
        )

        if acknowledgement_state == 0:

            try:

                acknowledged = acknowledge_product_purchase(
                    package_name,
                    product_id,
                    purchase_token
                )

            except ValueError:

                return Response(
                    {
                        "error": (
                            "Purchase verified, but Google Play "
                            "acknowledgement failed. Please retry."
                        )
                    },
                    status=status.HTTP_502_BAD_GATEWAY
                )

        elif acknowledgement_state == 1:

            acknowledged = True

        else:

            return Response(
                {
                    "error": (
                        "Invalid Google Play acknowledgement state."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Convert Google purchase timestamp
        purchase_time = verification.get("purchase_time_millis")

        if purchase_time:

            from datetime import datetime, timezone as dt_timezone

            purchase_time = datetime.fromtimestamp(
                int(purchase_time) / 1000,
                tz=dt_timezone.utc
            )

        else:

            purchase_time = None

        now = timezone.now()

        try:

            with transaction.atomic():

                # Save verified Google Play purchase
                purchase = GooglePlayPurchases.objects.create(
                    student=request.user,
                    course=course,
                    package_name=package_name,
                    product_id=product_id,
                    purchase_token_hash=token_hash,
                    google_order_id=verification.get("google_order_id"),
                    purchase_state="purchased",
                    acknowledged=acknowledged,
                    purchase_time=purchase_time,
                    verified_at=now
                )

                # Enroll student after successful payment
                enrollment, created = Enrollments.objects.get_or_create(
                    student=request.user,
                    course=course,
                    defaults={
                        "enrollment_date": now,
                        "status": "active",
                        "progress_percentage": 0,
                        "completed_at": None,
                        "created_at": now,
                        "updated_at": now
                    }
                )

                # Restore active status if previously inactive
                if not created and enrollment.status != "completed":

                    enrollment.status = "active"
                    enrollment.updated_at = now

                    enrollment.save(
                        update_fields=[
                            "status",
                            "updated_at"
                        ]
                    )

        except Exception:

            return Response(
                {
                    "error": (
                        "Purchase could not be saved. Please retry."
                    )
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Successful response
        return Response(
            {
                "message": (
                    "Google Play purchase verified successfully."
                ),
                "purchase_id": purchase.id,
                "course_id": course.id,
                "course_title": course.title,
                "enrollment_id": enrollment.id,
                "enrollment_status": enrollment.status,
                "purchase_state": purchase.purchase_state,
                "acknowledged": purchase.acknowledged
            },
            status=status.HTTP_200_OK
        )
