
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from core.models import Users, Categories, Courses, Modules, Lessons
from django.db import transaction

now = timezone.now()

with transaction.atomic():

    # 1. Create Instructor
    instructor, _ = Users.objects.get_or_create(
        email="instructor@example.com",
        defaults={
            "password": make_password("DemoPass123!"),
            "full_name": "Demo Instructor",
            "role": "instructor",
            "is_verified": 1,
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    # 2. Create Student
    student, _ = Users.objects.get_or_create(
        email="student@example.com",
        defaults={
            "password": make_password("DemoPass123!"),
            "full_name": "Demo Student",
            "role": "student",
            "is_verified": 1,
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    # 3. Create Categories
    programming, _ = Categories.objects.get_or_create(
        slug="programming",
        defaults={
            "name": "Programming",
            "icon": None,
            "parent_id": None,
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    design, _ = Categories.objects.get_or_create(
        slug="web-design",
        defaults={
            "name": "Web Design",
            "icon": None,
            "parent_id": None,
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    # 4. Create Courses
    python_course, _ = Courses.objects.get_or_create(
        slug="python-basics",
        defaults={
            "instructor": instructor,
            "category": programming,
            "title": "Python Basics",
            "description": "Learn Python programming from basics.",
            "thumbnail_url": None,
            "level": "beginner",
            "is_free": 1,
            "price": 0,
            "currency": "INR",
            "status": "published",
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    web_course, _ = Courses.objects.get_or_create(
        slug="web-design-basics",
        defaults={
            "instructor": instructor,
            "category": design,
            "title": "Web Design Basics",
            "description": "Learn the fundamentals of web design.",
            "thumbnail_url": None,
            "level": "beginner",
            "is_free": 0,
            "price": 999,
            "currency": "INR",
            "status": "published",
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    # 5. Create Modules
    python_module, _ = Modules.objects.get_or_create(
        course=python_course,
        sort_order=1,
        defaults={
            "title": "Introduction to Python",
            "description": "Python fundamentals",
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    web_module, _ = Modules.objects.get_or_create(
        course=web_course,
        sort_order=1,
        defaults={
            "title": "Introduction to Web Design",
            "description": "Web design fundamentals",
            "is_active": 1,
            "created_at": now,
            "updated_at": now,
        }
    )

    # 6. Create Lessons
    lesson_data = [
        (python_module, "What is Python?", 1, True),
        (python_module, "Python Variables", 2, False),
        (web_module, "Introduction to HTML", 1, True),
        (web_module, "Introduction to CSS", 2, False),
    ]

    for module, title, order, preview in lesson_data:
        Lessons.objects.get_or_create(
            module=module,
            sort_order=order,
            defaults={
                "title": title,
                "content_type": "text",
                "content_url": None,
                "content_text": f"This is sample lesson content for {title}.",
                "duration_seconds": 300,
                "is_preview": int(preview),
                "is_active": 1,
                "created_at": now,
                "updated_at": now,
            }
        )

print("Sample data inserted successfully!")
print("Instructor:", instructor.email)
print("Student:", student.email)
print("Courses:", python_course.title, "and", web_course.title)
