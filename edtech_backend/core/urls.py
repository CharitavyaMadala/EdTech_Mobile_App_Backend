
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterAPIView,
    LoginAPIView,
    CourseListAPIView,
    CourseDetailAPIView,
    CourseCurriculumAPIView,
    VideoProgressAPIView,
    QuizDetailAPIView,
    QuizSubmissionAPIView,
    BunnyVideoUploadAPIView,
    BunnyVideoPlaybackAPIView,
    DeviceTokenAPIView,
    CertificateAPIView,
    CertificateVerificationAPIView,
    FreeCourseEnrollmentAPIView,
    CreatePaymentOrderAPIView,
    VerifyPaymentAPIView,
    RazorpayWebhookAPIView,
    GooglePlayPurchaseAPIView,
)

urlpatterns = [

    # Registration API
    path("register/", RegisterAPIView.as_view(), name="register"),

    # Login API
    path("login/", LoginAPIView.as_view(), name="login"),
    # Login API

   # JWT Token Refresh API
   path(
       "token/refresh/",
       TokenRefreshView.as_view(),
       name="token_refresh"
       ),

    # Course List API
    path("courses/", CourseListAPIView.as_view(), name="course-list"),

    # Free Course Enrollment API
    path(
        "courses/free-enrollment/",
        FreeCourseEnrollmentAPIView.as_view(),
        name="free-course-enrollment"
    ),

    # Course Detail API
    path(
        "courses/<slug:slug>/",
        CourseDetailAPIView.as_view(),
        name="course-detail"
    ),

    # Course Curriculum API
    path(
        "courses/<slug:slug>/curriculum/",
        CourseCurriculumAPIView.as_view(),
        name="course-curriculum"
    ),

    # Video Progress API
    path("progress/", VideoProgressAPIView.as_view(), name="video-progress"),

    # Quiz APIs
    path("quizzes/<int:quiz_id>/", QuizDetailAPIView.as_view(), name="quiz-detail"),
    path(
        "quizzes/<int:quiz_id>/submit/",
        QuizSubmissionAPIView.as_view(),
        name="quiz-submit"
    ),

    # Bunny Video APIs
    path("videos/upload/", BunnyVideoUploadAPIView.as_view(), name="video-upload"),
    path(
        "lessons/<int:lesson_id>/playback/",
        BunnyVideoPlaybackAPIView.as_view(),
        name="video-playback"
    ),

    # Device Token API
    path("device-token/", DeviceTokenAPIView.as_view(), name="device-token"),

    # Certificate Generation API
    path(
        "courses/<slug:slug>/certificate/",
        CertificateAPIView.as_view(),
        name="course-certificate"
    ),

    # Certificate Verification API
    path(
        "certificates/verify/<str:verification_code>/",
        CertificateVerificationAPIView.as_view(),
        name="certificate-verify"
    ),

    # Razorpay Create Payment Order API
    path(
        "payments/create-order/",
        CreatePaymentOrderAPIView.as_view(),
        name="create-payment-order"
    ),

    # Razorpay Verify Payment API
    path(
        "payments/verify/",
        VerifyPaymentAPIView.as_view(),
        name="verify-payment"
    ),

    # Razorpay Webhook API
    path(
        "payments/webhook/",
        RazorpayWebhookAPIView.as_view(),
        name="razorpay-webhook"
    ),

    path(
    "payments/google-play/verify/",
    GooglePlayPurchaseAPIView.as_view(),
    name="google-play-verify"
    ),
]