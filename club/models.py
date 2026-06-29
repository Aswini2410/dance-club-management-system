"""
Data models for artists, attendance, injuries, and performance statistics.
Includes age validation (7-70) and minor safeguards.
"""
import uuid
from datetime import date

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    DIRECTOR = 'director', 'Director'
    COACH = 'coach', 'Coach'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COACH)
    phone = models.CharField(max_length=20, blank=True)
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    lockout_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    first_login = models.BooleanField(default=True)

    # Add these two fields for 2FA
    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_expiry = models.DateTimeField(blank=True, null=True)
    is_2fa_enabled = models.BooleanField(default=False)  # Track if user has enabled 2FA

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username} ({self.get_role_display()})'

    @property
    def is_director(self):
        return self.role == Role.DIRECTOR

    @property
    def is_coach(self):
        return self.role == Role.COACH

    def is_locked_out(self):
        if self.lockout_until and self.lockout_until > timezone.now():
            return True
        return False


class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    season = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class TeamMembership(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='team_memberships')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='memberships')
    is_head_coach = models.BooleanField(default=False)
    joined_at = models.DateField(auto_now_add=True)
    left_at = models.DateField(null=True, blank=True)

    class Meta:
        unique_together = [['user', 'team']]
        verbose_name_plural = 'team memberships'

    def __str__(self):
        return f'{self.user.username} -> {self.team.name}'


def validate_artist_age(dob):
    """Artists must be between 7 and 70 years old."""
    today = date.today()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 7 or age > 70:
        raise ValidationError(f'Artist age must be between 7 and 70 (current age: {age}).')


class Artist(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        ALUMNI = 'alumni', 'Alumni'
        WITHDRAWN = 'withdrawn', 'Withdrawn'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    legal_first_name = models.CharField(max_length=100)
    legal_last_name = models.CharField(max_length=100)
    preferred_name = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField(validators=[validate_artist_age])
    gender = models.CharField(max_length=50, blank=True)
    emergency_contact_name = models.CharField(max_length=255)
    emergency_contact_phone = models.CharField(max_length=30)
    medical_notes = models.TextField(blank=True, help_text='Summary only; detailed notes in injury records.')
    photo_consent = models.BooleanField(default=False)
    data_consent = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    teams = models.ManyToManyField(Team, through='ArtistTeamAssignment', related_name='artists')
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='artists_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['legal_last_name', 'legal_first_name']

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        if self.preferred_name:
            return f'{self.preferred_name} {self.legal_last_name}'
        return f'{self.legal_first_name} {self.legal_last_name}'

    @property
    def age(self):
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def is_minor(self):
        return self.age < 18

    def clean(self):
        super().clean()
        validate_artist_age(self.date_of_birth)
        if self.is_minor and not self.data_consent:
            raise ValidationError(
                {'data_consent': 'Parent/guardian data processing consent is required for minors.'}
            )


class Guardian(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    relationship = models.CharField(max_length=50, default='Parent/Guardian')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.first_name} {self.last_name}'


class ArtistGuardian(models.Model):
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='guardian_links')
    guardian = models.ForeignKey(Guardian, on_delete=models.CASCADE, related_name='artist_links')
    is_primary = models.BooleanField(default=True)

    class Meta:
        unique_together = [['artist', 'guardian']]


class ArtistTeamAssignment(models.Model):
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    joined_at = models.DateField(default=date.today)
    left_at = models.DateField(null=True, blank=True)

    class Meta:
        unique_together = [['artist', 'team']]


class AttendanceStatus(models.TextChoices):
    PRESENT = 'present', 'Present'
    ABSENT_EXCUSED = 'absent_excused', 'Absent (Excused)'
    ABSENT_UNEXCUSED = 'absent_unexcused', 'Absent (Unexcused)'
    LATE = 'late', 'Late'


class AttendanceRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='attendance_records')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='attendance_records')
    session_date = models.DateField()
    status = models.CharField(max_length=20, choices=AttendanceStatus.choices)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['artist', 'team', 'session_date']]
        ordering = ['-session_date']

    def __str__(self):
        return f'{self.artist} - {self.session_date} ({self.status})'


class InjurySeverity(models.TextChoices):
    MINOR = 'minor', 'Minor'
    MODERATE = 'moderate', 'Moderate'
    SEVERE = 'severe', 'Severe'


class InjuryVisibility(models.TextChoices):
    COACHES = 'coaches', 'Coaches & Directors'
    DIRECTORS_ONLY = 'directors_only', 'Directors Only'


class Injury(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='injuries')
    reported_date = models.DateField()
    injury_type = models.CharField(max_length=100)
    body_area = models.CharField(max_length=100)
    severity = models.CharField(max_length=20, choices=InjurySeverity.choices)
    description = models.TextField()
    treatment_notes = models.TextField(blank=True)
    return_to_activity_date = models.DateField(null=True, blank=True)
    cleared_by_medical = models.BooleanField(default=False)
    visibility = models.CharField(
        max_length=20, choices=InjuryVisibility.choices, default=InjuryVisibility.COACHES
    )
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-reported_date']
        verbose_name_plural = 'injuries'


class PerformanceEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    event_date = models.DateField()
    location = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-event_date']

    def __str__(self):
        return f'{self.name} ({self.event_date})'
    

class PerformanceStatistic(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='performance_stats')
    team = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True)
    event = models.ForeignKey(
        PerformanceEvent, on_delete=models.SET_NULL, null=True, blank=True, related_name='statistics'
    )
    metric_name = models.CharField(max_length=100)
    metric_value = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']
        verbose_name_plural = 'performance statistics'


class AuditAction(models.TextChoices):
    CREATE = 'CREATE', 'Create'
    READ = 'READ', 'Read'
    UPDATE = 'UPDATE', 'Update'
    DELETE = 'DELETE', 'Delete'
    LOGIN = 'LOGIN', 'Login'
    LOGOUT = 'LOGOUT', 'Logout'
    LOGIN_FAILED = 'LOGIN_FAILED', 'Login Failed'
    EXPORT = 'EXPORT', 'Export'

class ArtistUser(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    artist = models.OneToOneField(Artist, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} -> {self.artist.display_name}"



class AuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=AuditAction.choices)
    resource_type = models.CharField(max_length=50)
    resource_id = models.CharField(max_length=50, blank=True)
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class TimetablePDF(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200, default='Weekly Timetable')
    pdf_file = models.FileField(upload_to='timetables/')
    version = models.CharField(max_length=20, default='1.0')
    description = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Timetable PDF'
        verbose_name_plural = 'Timetable PDFs'

    def __str__(self):
        return f"{self.title} - v{self.version}"

    @property
    def filename(self):
        return self.pdf_file.name.split('/')[-1]
