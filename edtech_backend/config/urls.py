
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from core.views import payment_test_page

urlpatterns = [
    path("admin/", admin.site.urls),

    # API routes
    path("api/", include("core.urls")),

    # Razorpay Test Checkout Page
    path("payment-test/", payment_test_page, name="payment-test"),
]

# Media files
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
