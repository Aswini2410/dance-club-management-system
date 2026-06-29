"""Session timeout and security response headers."""
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse


class SessionTimeoutMiddleware:
    """Expire session after inactivity (OWASP session management)."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.timeout = getattr(settings, 'CLUB_SESSION_TIMEOUT_SECONDS', 1800)

    def __call__(self, request):
        if request.user.is_authenticated:
            last_activity = request.session.get('last_activity')
            now = time.time()
            if last_activity and (now - last_activity) > self.timeout:
                logout(request)
                messages.warning(request, 'Your session expired due to inactivity. Please log in again.')
                return redirect(reverse('club:login'))
            request.session['last_activity'] = now
        return self.get_response(request)


class SecurityHeadersMiddleware:
    """Additional security headers beyond Django defaults."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response['X-Content-Type-Options'] = 'nosniff'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        if not settings.DEBUG:
            response['Content-Security-Policy'] = (
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; frame-ancestors 'none'"
            )
        return response
