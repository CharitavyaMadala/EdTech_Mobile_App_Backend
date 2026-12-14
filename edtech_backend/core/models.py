
from django.db import models

class Users(models.Model):
    id = models.BigAutoField(primary_key=True)
    email = models.CharField(unique=True, max_length=255)
    mobile_number = models.CharField(
        max_length=20, unique=True, blank=True, null=True
    )
    password = models.CharField(max_length=255)
    full_name = models.CharField(max_length=150)
    photo_url = models.TextField(blank=True, null=True)
    role = models.CharField(max_length=10)
    is_verified = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'users'

class Categories(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    slug = models.CharField(unique=True, max_length=120)
    icon = models.CharField(max_length=255, blank=True, null=True)
    parent = models.ForeignKey(
        'self', on_delete=models.DO_NOTHING, blank=True, null=True
    )
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'categories'

class Courses(models.Model):
    id = models.BigAutoField(primary_key=True)
    instructor = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    category = models.ForeignKey(
        Categories, on_delete=models.DO_NOTHING
    )
    title = models.CharField(max_length=200)
    slug = models.CharField(unique=True, max_length=220)
    description = models.TextField(blank=True, null=True)
    thumbnail_url = models.TextField(blank=True, null=True)
    level = models.CharField(max_length=12)
    is_free = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=9)
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'courses'

class Modules(models.Model):
    id = models.BigAutoField(primary_key=True)
    course = models.ForeignKey(
        Courses, on_delete=models.DO_NOTHING
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    sort_order = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'modules'
        unique_together = (('course', 'sort_order'),)

class Lessons(models.Model):
    id = models.BigAutoField(primary_key=True)
    module = models.ForeignKey(
        Modules, on_delete=models.DO_NOTHING
    )
    title = models.CharField(max_length=200)
    content_type = models.CharField(max_length=8)
    content_url = models.TextField(blank=True, null=True)
    content_text = models.TextField(blank=True, null=True)
    duration_seconds = models.IntegerField()
    is_preview = models.IntegerField()
    sort_order = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'lessons'
        unique_together = (('module', 'sort_order'),)

class Enrollments(models.Model):
    id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    course = models.ForeignKey(
        Courses, on_delete=models.DO_NOTHING
    )
    enrollment_date = models.DateTimeField()
    status = models.CharField(max_length=9)
    progress_percentage = models.DecimalField(
        max_digits=5, decimal_places=2
    )
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'enrollments'
        unique_together = (('student', 'course'),)

class LessonProgress(models.Model):
    id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    lesson = models.ForeignKey(
        Lessons, on_delete=models.DO_NOTHING
    )
    progress_percentage = models.DecimalField(
        max_digits=5, decimal_places=2
    )
    last_position_seconds = models.IntegerField()
    is_completed = models.IntegerField()
    device_type = models.CharField(max_length=7)
    last_accessed_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'lesson_progress'
        unique_together = (('student', 'lesson'),)

class Bookmarks(models.Model):
    id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    lesson = models.ForeignKey(
        Lessons, on_delete=models.DO_NOTHING
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'bookmarks'
        unique_together = (('student', 'lesson'),)

class Assessments(models.Model):
    id = models.BigAutoField(primary_key=True)
    course = models.ForeignKey(
        Courses, on_delete=models.DO_NOTHING
    )
    module = models.ForeignKey(
        Modules, on_delete=models.DO_NOTHING, blank=True, null=True
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    assessment_type = models.CharField(max_length=10)
    total_marks = models.DecimalField(max_digits=8, decimal_places=2)
    passing_marks = models.DecimalField(max_digits=8, decimal_places=2)
    due_date = models.DateTimeField(blank=True, null=True)
    allow_late_submission = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'assessments'

class Quizzes(models.Model):
    id = models.BigAutoField(primary_key=True)
    course = models.ForeignKey(
        Courses, on_delete=models.DO_NOTHING
    )
    module = models.ForeignKey(
        Modules, on_delete=models.DO_NOTHING, blank=True, null=True
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    total_marks = models.DecimalField(max_digits=8, decimal_places=2)
    passing_marks = models.DecimalField(max_digits=8, decimal_places=2)
    time_limit_minutes = models.IntegerField()
    max_attempts = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'quizzes'

class QuizQuestions(models.Model):
    id = models.BigAutoField(primary_key=True)
    quiz = models.ForeignKey(
        Quizzes, on_delete=models.DO_NOTHING
    )
    question_text = models.TextField()
    marks = models.DecimalField(max_digits=8, decimal_places=2)
    sort_order = models.IntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'quiz_questions'

class QuizOptions(models.Model):
    id = models.BigAutoField(primary_key=True)
    question = models.ForeignKey(
        QuizQuestions, on_delete=models.DO_NOTHING
    )
    option_text = models.TextField()
    is_correct = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'quiz_options'

class QuizSubmissions(models.Model):
    id = models.BigAutoField(primary_key=True)
    quiz = models.ForeignKey(
        Quizzes, on_delete=models.DO_NOTHING
    )
    student = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    attempt_number = models.IntegerField()
    score = models.DecimalField(max_digits=8, decimal_places=2)
    total_marks = models.DecimalField(max_digits=8, decimal_places=2)
    is_passed = models.IntegerField()
    started_at = models.DateTimeField()
    submitted_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'quiz_submissions'

class QuizSubmissionAnswers(models.Model):
    id = models.BigAutoField(primary_key=True)
    submission = models.ForeignKey(
        QuizSubmissions, on_delete=models.DO_NOTHING
    )
    question = models.ForeignKey(
        QuizQuestions, on_delete=models.DO_NOTHING
    )
    selected_option = models.ForeignKey(
        QuizOptions, on_delete=models.DO_NOTHING
    )
    is_correct = models.IntegerField()
    marks_awarded = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        managed = False
        db_table = 'quiz_submission_answers'
        unique_together = (('submission', 'question'),)

class DeviceTokens(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        Users,
        on_delete=models.DO_NOTHING,
        db_column='user_id'
    )
    device_token = models.TextField()
    platform = models.CharField(max_length=7)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'device_tokens'

class Certificates(models.Model):
    id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(
        Users, on_delete=models.DO_NOTHING
    )
    course = models.ForeignKey(
        Courses, on_delete=models.DO_NOTHING
    )
    enrollment = models.OneToOneField(
        Enrollments, on_delete=models.DO_NOTHING
    )
    certificate_number = models.CharField(unique=True, max_length=100)
    verification_code = models.CharField(unique=True, max_length=100)
    certificate_url = models.TextField(blank=True, null=True)
    issued_at = models.DateTimeField()
    status = models.CharField(max_length=7)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'certificates'

# ==========================================
# RAZORPAY PAYMENTS MODEL
# ==========================================

class Payments(models.Model):
    id = models.BigAutoField(primary_key=True)

    student = models.ForeignKey(
        Users,
        on_delete=models.DO_NOTHING,
        db_column='student_id'
    )

    course = models.ForeignKey(
        Courses,
        on_delete=models.DO_NOTHING,
        db_column='course_id'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default='INR'
    )

    razorpay_order_id = models.CharField(
        max_length=100,
        unique=True
    )

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        unique=True
    )

    razorpay_signature = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        default='created'
    )

    created_at = models.DateTimeField(
        blank=True,
        null=True
    )

    updated_at = models.DateTimeField(
        blank=True,
        null=True
    )

    class Meta:
        managed = False
        db_table = 'payments'

# ==========================================
# GOOGLE PLAY BILLING PURCHASES MODEL
# ==========================================

class GooglePlayPurchases(models.Model):

    id = models.BigAutoField(primary_key=True)

    student = models.ForeignKey(
        Users,
        on_delete=models.DO_NOTHING,
        db_column="student_id"
    )

    course = models.ForeignKey(
        Courses,
        on_delete=models.DO_NOTHING,
        db_column="course_id"
    )

    package_name = models.CharField(max_length=255)

    product_id = models.CharField(max_length=255)

    # Store SHA-256 hash instead of the original purchase token
    purchase_token_hash = models.CharField(
        max_length=64,
        unique=True
    )

    google_order_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    purchase_state = models.CharField(
        max_length=20,
        default="pending"
    )

    acknowledged = models.BooleanField(default=False)

    purchase_time = models.DateTimeField(
        blank=True,
        null=True
    )

    verified_at = models.DateTimeField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = "google_play_purchases"

    def __str__(self):
        return f"{self.product_id} - {self.purchase_state}"

# ==========================================
# GOOGLE PLAY PRODUCT MAPPING MODEL
# ==========================================

class GooglePlayProductMappings(models.Model):

    id = models.BigAutoField(primary_key=True)

    course = models.OneToOneField(
        Courses,
        on_delete=models.DO_NOTHING,
        db_column="course_id"
    )

    product_id = models.CharField(
        max_length=255,
        unique=True
    )

    package_name = models.CharField(max_length=255)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = "google_play_product_mappings"

    def __str__(self):
        return f"{self.product_id} - {self.course.title}"