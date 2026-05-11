from __future__ import annotations

import os
import unittest

from fastapi import HTTPException

from APP.CMS_BASICS.Course.Course import Course
from APP.CMS_BASICS.Login_resister.UserRepository import UserRepository
from APP.CMS_BASICS.Login_resister.UserService import UserService
from APP.CMS_BASICS.Student.Student import Student
from APP.CMS_BASICS.Student.StudentRepository import StudentRepository
from APP.Utils.Config.AppConfig import clearSettingsCache
from APP.Utils.Database.DatabaseConfig import initializeDatabase, resetDatabaseState, sessionContext


class RequestObject:
    def __init__(self, username: str, password: str, email: str, role: str, studentId: int | None) -> None:
        self.username = username
        self.password = password
        self.email = email
        self.role = role
        self.studentId = studentId


class UserStudentLinkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.originalEnv = os.environ.copy()
        os.environ.update(
            {
                "APP_ENV": "test",
                "DB_URL": "sqlite+pysqlite:///:memory:",
                "AUTO_INITIALIZE_SCHEMA": "true",
                "RUN_MIGRATIONS_ON_STARTUP": "false",
                "JWT_SECRET": "test-secret-value",
                "CORS_ALLOWED_ORIGIN_PATTERNS": "http://localhost:3000",
                "TRUSTED_HOSTS": "testserver,localhost,127.0.0.1",
            }
        )
        clearSettingsCache()
        resetDatabaseState()
        initializeDatabase()

    def tearDown(self) -> None:
        resetDatabaseState()
        clearSettingsCache()
        os.environ.clear()
        os.environ.update(self.originalEnv)

    def test_student_can_only_be_linked_once(self) -> None:
        with sessionContext() as session:
            course = Course()
            course.courseCode = "BCA101"
            course.courseName = "BCA"
            course.courseDescription = "Course"
            session.add(course)

            student = Student()
            student.firstName = "Rohit"
            student.lastName = "Verma"
            student.dob = __import__("datetime").date(2004, 8, 22)
            student.gender = "Male"
            student.phoneNumber = "9898989898"
            student.email = "rohit.verma@example.com"
            student.courseCode = course.courseCode
            student.admissionDate = __import__("datetime").date(2022, 7, 1)
            session.add(student)
            session.flush()

            service = UserService(session, UserRepository(session), StudentRepository(session))
            request1 = RequestObject("rohit1", "student12345", "rohit1@example.com", "Student", student.studentId)
            service.createUser(request1)

            request2 = RequestObject("rohit2", "student12345", "rohit2@example.com", "Student", student.studentId)
            with self.assertRaises(HTTPException) as context:
                service.createUser(request2)

            self.assertEqual(context.exception.status_code, 400)
            self.assertEqual(context.exception.detail, "Student is already linked to another user")
