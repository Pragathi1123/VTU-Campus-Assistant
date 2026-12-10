
from dotenv import load_dotenv

load_dotenv()

from database import (
    initialize_database,
    register_student,
    login_student
)

initialize_database()

print("Testing student registration...")

success, message = register_student(
    "Test Student",
    "teststudent@example.com",
    "password123"
)

print(message)

print("\nTesting student login...")

student = login_student(
    "teststudent@example.com",
    "password123"
)

if student:
    print("STUDENT LOGIN SUCCESSFUL!")
    print(student)
else:
    print("STUDENT LOGIN FAILED!")

print("\nTesting admin login...")

admin = login_student(
    "admin@vtuassistant.com",
    "Admin@123"
)

if admin:
    print("ADMIN LOGIN SUCCESSFUL!")
    print(admin)
else:
    print("ADMIN LOGIN FAILED! Check your .env credentials.")
