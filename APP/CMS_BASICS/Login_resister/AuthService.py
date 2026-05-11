from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from APP.CMS_BASICS.Login_resister.AuthDTO import AuthResponseDTO, LogoutRequest, RefreshRequest
from APP.CMS_BASICS.Login_resister.JwtUtil import JwtUtil
from APP.CMS_BASICS.Login_resister.RefreshToken import RefreshToken
from APP.CMS_BASICS.Login_resister.RefreshTokenRepository import RefreshTokenRepository
from APP.CMS_BASICS.dashbordbyusers.LoginDashboardService import LoginDashboardService
from APP.Utils.Config.AppConfig import getSettings, utcNow
from APP.Utils.Config.SecurityConfig import hashPassword, verifyPassword
from APP.CMS_BASICS.Student.Student import Student
from APP.CMS_BASICS.Student.StudentRepository import StudentRepository
from APP.CMS_BASICS.Login_resister.User import User
from APP.CMS_BASICS.Login_resister.UserRepository import UserRepository
from APP.Utils.Helpers import Helpers
from APP.Utils.Validators import Validators


class AuthService:
    def __init__(
        self,
        session: Session,
        userRepository: UserRepository,
        studentRepository: StudentRepository,
        refreshTokenRepository: RefreshTokenRepository,
        jwtUtil: JwtUtil,
        loginDashboardService: LoginDashboardService | None = None,
    ) -> None:
        self.session = session
        self.userRepository = userRepository
        self.studentRepository = studentRepository
        self.refreshTokenRepository = refreshTokenRepository
        self.jwtUtil = jwtUtil
        self.loginDashboardService = loginDashboardService
        self.settings = getSettings()

    def register(self, request, userAgent: str | None = None, ipAddress: str | None = None) -> AuthResponseDTO:
        username = Helpers.trimToNull(request.username)
        email = Helpers.trimToNull(request.email)
        role = Validators.normalizeRequiredChoice(request.role, Validators.USER_ROLES, "role")

        Validators.requireText(username, "username")
        Validators.requireText(request.password, "password")
        Validators.requireText(email, "email")

        if self.userRepository.existsByUsername(username):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")
        if self.userRepository.existsByEmail(email.lower()):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")

        student = self.resolveStudentLink(role, request.studentId)
        user = User()
        user.username = username
        user.passwordHash = hashPassword(request.password)
        user.email = email.lower()
        user.role = role
        user.student = student
        user.studentId = student.studentId if student is not None else None
        saved = self.userRepository.save(user)
        return self.issueSession(saved, includeDashboard=False, userAgent=userAgent, ipAddress=ipAddress)

    def login(self, request, userAgent: str | None = None, ipAddress: str | None = None) -> AuthResponseDTO:
        Validators.requireText(request.username, "username")
        Validators.requireText(request.password, "password")

        user = self.userRepository.findByUsername(request.username.strip())
        if user is None or not verifyPassword(request.password, user.passwordHash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

        return self.issueSession(user, includeDashboard=True, userAgent=userAgent, ipAddress=ipAddress)

    def refresh(self, request: RefreshRequest, userAgent: str | None = None, ipAddress: str | None = None) -> AuthResponseDTO:
        Validators.requireText(request.refreshToken, "refreshToken")
        now = utcNow()
        refreshToken = self.refreshTokenRepository.findActiveByTokenHash(self.hashRefreshToken(request.refreshToken), now)
        if refreshToken is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is invalid or expired")

        user = self.userRepository.findById(refreshToken.userId)
        if user is None:
            self.refreshTokenRepository.revoke(refreshToken, now)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is invalid or expired")

        self.refreshTokenRepository.revoke(refreshToken, now)
        return self.issueSession(user, includeDashboard=True, userAgent=userAgent, ipAddress=ipAddress)

    def logout(self, request: LogoutRequest) -> None:
        Validators.requireText(request.refreshToken, "refreshToken")
        refreshToken = self.refreshTokenRepository.findActiveByTokenHash(self.hashRefreshToken(request.refreshToken), utcNow())
        if refreshToken is not None:
            self.refreshTokenRepository.revoke(refreshToken, utcNow())

    def issueSession(
        self,
        user: User,
        includeDashboard: bool,
        userAgent: str | None = None,
        ipAddress: str | None = None,
    ) -> AuthResponseDTO:
        accessToken = self.jwtUtil.generateToken(user.username, user.role)
        refreshTokenValue = secrets.token_urlsafe(48)
        issuedAt = utcNow()
        expiresAt = issuedAt + timedelta(minutes=self.settings.jwtExpirationMinutes)
        refreshToken = RefreshToken()
        refreshToken.userId = user.userId  # type: ignore[assignment]
        refreshToken.tokenHash = self.hashRefreshToken(refreshTokenValue)  # type: ignore[assignment]
        refreshToken.userAgent = Helpers.trimToNull(userAgent)
        refreshToken.ipAddress = Helpers.trimToNull(ipAddress)
        refreshToken.issuedAt = issuedAt
        refreshToken.expiresAt = issuedAt + timedelta(days=self.settings.refreshTokenExpirationDays)
        self.refreshTokenRepository.save(refreshToken)
        self.refreshTokenRepository.deleteExpired(issuedAt)
        self.refreshTokenRepository.revokeOlderTokens(user.userId, self.settings.maxActiveRefreshTokensPerUser, issuedAt)
        return self.authPayload(
            user,
            accessToken=accessToken,
            refreshToken=refreshTokenValue,
            issuedAt=issuedAt,
            expiresAt=expiresAt,
            includeDashboard=includeDashboard,
        )

    def authPayload(
        self,
        user: User,
        accessToken: str,
        refreshToken: str,
        issuedAt,
        expiresAt,
        includeDashboard: bool = False,
    ) -> AuthResponseDTO:
        dashboard = self.loginDashboardService.getDashboardForUser(user) if includeDashboard and self.loginDashboardService is not None else None
        return AuthResponseDTO(
            token=accessToken,
            accessToken=accessToken,
            refreshToken=refreshToken,
            issuedAt=issuedAt,
            expiresAt=expiresAt,
            userId=user.userId,
            username=user.username,
            email=user.email,
            role=user.role,
            studentId=user.student.studentId if user.student is not None else user.studentId,
            dashboard=dashboard,
        )

    def hashRefreshToken(self, value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def resolveStudentLink(self, role: str, studentId: int | None) -> Student | None:
        if role.lower() == "student":
            Validators.require(studentId is not None, "studentId is required for Student role")
        elif studentId is not None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="studentId can only be linked to Student role")

        if studentId is None:
            return None
        student = self.studentRepository.findById(studentId)
        if student is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
        if self.userRepository.existsByStudentId(studentId):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student is already linked to another user")
        return student
