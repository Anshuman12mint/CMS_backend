from __future__ import annotations

import importlib
import os
import unittest
from datetime import date

from fastapi.testclient import TestClient

from APP.CMS_BASICS.Course.Course import Course
from APP.CMS_BASICS.Login_resister.UserRepository import UserRepository
from APP.CMS_BASICS.Login_resister.UserService import UserService
from APP.CMS_BASICS.Student.Student import Student
from APP.CMS_BASICS.Student.StudentRepository import StudentRepository
from APP.Utils.Config.AppConfig import clearSettingsCache
from APP.Utils.Database.DatabaseConfig import initializeDatabase, resetDatabaseState, sessionContext
from APP.Utils.Security.LoginRateLimiter import loginRateLimiter


class RequestObject:
    def __init__(self, username: str, password: str, email: str, role: str, studentId: int | None) -> None:
        self.username = username
        self.password = password
        self.email = email
        self.role = role
        self.studentId = studentId


class AuthSecurityIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.originalEnv = os.environ.copy()
        os.environ.update(
            {
                "APP_ENV": "test",
                "APP_VERSION": "test-build",
                "DB_URL": "sqlite+pysqlite:///:memory:",
                "DOCS_ENABLED": "false",
                "RUN_MIGRATIONS_ON_STARTUP": "false",
                "AUTO_INITIALIZE_SCHEMA": "true",
                "BOOTSTRAP_ADMIN_ENABLED": "true",
                "BOOTSTRAP_ADMIN_USERNAME": "admin",
                "BOOTSTRAP_ADMIN_PASSWORD": "admin12345",
                "BOOTSTRAP_ADMIN_EMAIL": "admin@example.com",
                "BOOTSTRAP_SAMPLE_DATA_ENABLED": "false",
                "JWT_SECRET": "test-secret-value",
                "CORS_ALLOWED_ORIGIN_PATTERNS": "http://localhost:3000",
                "TRUSTED_HOSTS": "testserver,localhost,127.0.0.1",
                "LOGIN_RATE_LIMIT_WINDOW_SECONDS": "300",
                "LOGIN_RATE_LIMIT_MAX_ATTEMPTS": "2",
                "LOGIN_RATE_LIMIT_LOCKOUT_SECONDS": "60",
                "REFRESH_TOKEN_EXPIRATION_DAYS": "7",
            }
        )

        clearSettingsCache()
        resetDatabaseState()
        loginRateLimiter.reset()
        initializeDatabase()

        import MainApplication

        self.mainApplication = importlib.reload(MainApplication)

    def tearDown(self) -> None:
        loginRateLimiter.reset()
        resetDatabaseState()
        clearSettingsCache()
        os.environ.clear()
        os.environ.update(self.originalEnv)

    def seedStudentUsers(self) -> tuple[Student, Student]:
        with sessionContext() as session:
            course = Course()
            course.courseCode = "BCA101"
            course.courseName = "BCA"
            course.courseDescription = "Course"
            session.add(course)

            studentOne = Student()
            studentOne.firstName = "Rohit"
            studentOne.lastName = "Verma"
            studentOne.dob = date(2004, 8, 22)
            studentOne.gender = "Male"
            studentOne.phoneNumber = "9898989898"
            studentOne.email = "rohit.verma@example.com"
            studentOne.courseCode = course.courseCode
            studentOne.admissionDate = date(2022, 7, 1)
            session.add(studentOne)

            studentTwo = Student()
            studentTwo.firstName = "Anita"
            studentTwo.lastName = "Sharma"
            studentTwo.dob = date(2004, 10, 9)
            studentTwo.gender = "Female"
            studentTwo.phoneNumber = "9797979797"
            studentTwo.email = "anita.sharma@example.com"
            studentTwo.courseCode = course.courseCode
            studentTwo.admissionDate = date(2022, 7, 1)
            session.add(studentTwo)
            session.flush()

            userService = UserService(session, UserRepository(session), StudentRepository(session))
            userService.createUser(RequestObject("rohit", "student12345", "rohit.user@example.com", "Student", studentOne.studentId))
            userService.createUser(RequestObject("anita", "student12345", "anita.user@example.com", "Student", studentTwo.studentId))

            return studentOne, studentTwo

    def test_login_response_supports_refresh_and_logout(self) -> None:
        with TestClient(self.mainApplication.createApp()) as client:
            loginResponse = client.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
            self.assertEqual(loginResponse.status_code, 200)
            loginPayload = loginResponse.json()
            self.assertIn("accessToken", loginPayload)
            self.assertIn("refreshToken", loginPayload)
            self.assertIn("expiresAt", loginPayload)

            refreshResponse = client.post("/api/auth/refresh", json={"refreshToken": loginPayload["refreshToken"]})
            self.assertEqual(refreshResponse.status_code, 200)
            refreshPayload = refreshResponse.json()
            self.assertIn("accessToken", refreshPayload)
            self.assertIn("refreshToken", refreshPayload)

            logoutResponse = client.post("/api/auth/logout", json={"refreshToken": refreshPayload["refreshToken"]})
            self.assertEqual(logoutResponse.status_code, 204)

            rejectedRefresh = client.post("/api/auth/refresh", json={"refreshToken": refreshPayload["refreshToken"]})
            self.assertEqual(rejectedRefresh.status_code, 401)

    def test_login_rate_limiting_blocks_repeated_failures(self) -> None:
        with TestClient(self.mainApplication.createApp()) as client:
            firstFailure = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
            secondFailure = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
            rateLimited = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})

        self.assertEqual(firstFailure.status_code, 401)
        self.assertEqual(secondFailure.status_code, 401)
        self.assertEqual(rateLimited.status_code, 429)

    def test_student_can_only_view_own_student_record_and_page(self) -> None:
        studentOne, studentTwo = self.seedStudentUsers()

        with TestClient(self.mainApplication.createApp()) as client:
            loginResponse = client.post("/api/auth/login", json={"username": "rohit", "password": "student12345"})
            self.assertEqual(loginResponse.status_code, 200)
            token = loginResponse.json()["accessToken"]
            headers = {"Authorization": f"Bearer {token}"}

            ownListResponse = client.get("/api/students/page", headers=headers)
            otherStudentResponse = client.get(f"/api/students/{studentTwo.studentId}", headers=headers)
            feeSpoofResponse = client.get(f"/api/fees?studentId={studentTwo.studentId}", headers=headers)
            dashboardSummaryResponse = client.get("/api/dashboard", headers=headers)

        self.assertEqual(ownListResponse.status_code, 200)
        pagePayload = ownListResponse.json()
        self.assertEqual(pagePayload["totalItems"], 1)
        self.assertEqual(pagePayload["items"][0]["studentId"], studentOne.studentId)
        self.assertEqual(otherStudentResponse.status_code, 403)
        self.assertEqual(feeSpoofResponse.status_code, 403)
        self.assertEqual(dashboardSummaryResponse.status_code, 403)
