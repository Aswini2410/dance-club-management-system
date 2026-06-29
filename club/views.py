
from datetime import date

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.contrib.auth import authenticate, login

import requests
from django.conf import settings

from .audit import log_action
from .forms import (
    ArtistForm,
    AttendanceForm,
    BulkAttendanceForm,
    GuardianForm,
    InjuryForm,
    PerformanceEventForm,
    PerformanceStatisticForm,
    SecureLoginForm,
    StaffUserForm,
    TeamForm,
    TeamMembershipForm,
    TimetablePDFForm,
)
from .models import (
    Artist,
    ArtistGuardian,
    ArtistUser,
    AttendanceRecord,
    AttendanceStatus,
    AuditAction,
    AuditLog,
    Injury,
    PerformanceEvent,
    PerformanceStatistic,
    Role,
    Team,
    TeamMembership,
    TimetablePDF,
    UserProfile,
)
from .permissions import (
    get_accessible_artists,
    get_accessible_teams,
    require_artist_access,
    require_director,
    require_team_access,
    user_can_view_injury,
    user_is_director,
)


def home(request):
    if request.user.is_authenticated:
        return redirect('club:dashboard')
    return redirect('club:login')

def welcome(request):  
    if request.user.is_authenticated:
        return redirect('club:dashboard')
    return render(request, 'club/welcome.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('club:dashboard')
    
    form = SecureLoginForm(request, data=request.POST or None)
    
    if request.method == 'POST':
        username = request.POST.get('username', '')
        
        # Check if this is OTP verification step
        otp_user_id = request.session.get('2fa_user_id')
        if otp_user_id:
            otp_code = request.POST.get('otp_code')
            if otp_code:
                try:
                    user = User.objects.get(id=otp_user_id)
                    user_profile = user.profile
                    
                    
                    if (user_profile.otp_code == otp_code and 
                        user_profile.otp_expiry and 
                        user_profile.otp_expiry > timezone.now()):
                        
                        # Clear OTP and session
                        user_profile.otp_code = None
                        user_profile.otp_expiry = None
                        user_profile.save()
                        del request.session['2fa_user_id']
                        
                        # Reset failed attempts and complete login
                        user_profile.failed_login_attempts = 0
                        user_profile.lockout_until = None
                        user_profile.save(update_fields=['failed_login_attempts', 'lockout_until'])
                        
                        login(request, user)
                        request.session['last_activity'] = timezone.now().timestamp()
                        log_action(request, AuditAction.LOGIN, 'user', user.pk)
                        messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                        
                        # Check if user needs to change password (first login)
                        if user_profile.first_login:
                            return redirect('club:force_password_change')
                        
                        # Redirect based on user role
                        if hasattr(user, 'artistuser'):
                            return redirect('club:artist_dashboard')
                        else:
                            return redirect('club:dashboard')
                    else:
                        messages.error(request, 'Invalid or expired verification code.')
                        return render(request, 'club/otp_verify.html')
                except User.DoesNotExist:
                    pass
        
        # 1. Check lockout
        try:
            profile = UserProfile.objects.select_related('user').get(user__username=username)
            if profile.is_locked_out():
                messages.error(request, 'Account temporarily locked. Try again later.')
                log_action(request, AuditAction.LOGIN_FAILED, 'user', username, {'reason': 'lockout'})
                return render(request, 'club/login.html', {'form': form, 'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY})
        except UserProfile.DoesNotExist:
            profile = None
        
        # 2. Check username/password first
        if form.is_valid():
            user = form.get_user()
            
            # Check if user has a profile
            if not hasattr(user, 'profile'):
                messages.error(request, 'Account not fully configured. Contact director.')
                log_action(request, AuditAction.LOGIN_FAILED, 'user', user.username, {'reason': 'no_profile'})
                return render(request, 'club/login.html', {'form': form, 'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY})
            
            # 3. reCAPTCHA validation (only after credentials are correct)
            recaptcha_response = request.POST.get('g-recaptcha-response')
            if not recaptcha_response:
                messages.error(request, 'Please complete the reCAPTCHA verification.')
                return render(request, 'club/login.html', {'form': form, 'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY})
            
            data = {
                'secret': settings.RECAPTCHA_PRIVATE_KEY,
                'response': recaptcha_response,
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            
            if not result.get('success'):
                messages.error(request, 'reCAPTCHA verification failed. Please try again.')
                return render(request, 'club/login.html', {'form': form, 'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY})
            
           # 4. Check if 2FA is enabled for this user
            if user.profile.is_2fa_enabled:
                # Generate OTP
                import random
                import datetime
                
                otp = str(random.randint(100000, 999999))
                user.profile.otp_code = otp
                user.profile.otp_expiry = datetime.datetime.now() + datetime.timedelta(minutes=5)
                user.profile.save()
                
                # DEBUG: Print to terminal
                print(f"OTP generated: {otp}")
                print(f"OTP Expiry set to: {user.profile.otp_expiry}")
                print(f"Current time: {datetime.datetime.now()}")
                
                # Store user ID in session
                request.session['2fa_user_id'] = user.id
                
                # Send email with OTP
                from django.core.mail import send_mail
                send_mail(
                    'Your 2FA Verification Code - Rhythmix Dance School',
                    f'Your verification code is: {otp}\n\nThis code expires in 5 minutes.\n\nIf you did not request this, please ignore this email.',
                    'noreply@rhythmix.com',
                    [user.email],
                    fail_silently=True,
                )
                
                # Show OTP verification page
                return render(request, 'club/otp_verify.html')
                        
            # No 2FA enabled - normal login
            profile = user.profile
            profile.failed_login_attempts = 0
            profile.lockout_until = None
            profile.save(update_fields=['failed_login_attempts', 'lockout_until'])
            login(request, user)
            request.session['last_activity'] = timezone.now().timestamp()
            log_action(request, AuditAction.LOGIN, 'user', user.pk)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            
            # Check if user needs to change password (first login)
            if hasattr(user, 'profile') and user.profile.first_login:
                return redirect('club:force_password_change')
            
            # Redirect based on user role
            if hasattr(user, 'artistuser'):
                return redirect('club:artist_dashboard')
            else:
                return redirect('club:dashboard')
        
        # 5. Failed login - invalid credentials
        if profile:
            profile.failed_login_attempts += 1
            if profile.failed_login_attempts >= settings.CLUB_MAX_LOGIN_ATTEMPTS:
                profile.lockout_until = timezone.now() + timezone.timedelta(
                    minutes=settings.CLUB_LOCKOUT_MINUTES
                )
                profile.failed_login_attempts = 0
            profile.save(update_fields=['failed_login_attempts', 'lockout_until'])
        log_action(request, AuditAction.LOGIN_FAILED, 'user', username)
        
        messages.error(request, 'Invalid username or password.')

    return render(request, 'club/login.html', {'form': form, 'recaptcha_site_key': settings.RECAPTCHA_PUBLIC_KEY})

@login_required
@require_http_methods(['POST'])
def toggle_2fa(request):
    if hasattr(request.user, 'profile'):
        request.user.profile.is_2fa_enabled = not request.user.profile.is_2fa_enabled
        request.user.profile.save()
        
        status = "enabled" if request.user.profile.is_2fa_enabled else "disabled"
        messages.success(request, f'Two-factor authentication {status}.')
    
    return redirect('club:dashboard')


@login_required
@require_POST
def logout_view(request):
    log_action(request, AuditAction.LOGOUT, 'user', request.user.pk)
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('club:login')

@login_required
@require_http_methods(['GET', 'POST'])
def force_password_change(request):
    # Only for users with first_login flag
    if not hasattr(request.user, 'profile') or not request.user.profile.first_login:
        return redirect('club:dashboard')
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return redirect('club:force_password_change')
        
        if new_password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('club:force_password_change')
        
        # Change password
        request.user.set_password(new_password)
        request.user.save()
        
        # Update first_login flag
        request.user.profile.first_login = False
        request.user.profile.save()
        
        # Re-login the user (password changed)
        from django.contrib.auth import login
        login(request, request.user)
        
        messages.success(request, 'Password changed successfully!')
        return redirect('club:dashboard')
    
    return render(request, 'club/force_password_change.html')

@login_required
def dashboard(request):
    # If user is an artist, redirect to artist dashboard
    if hasattr(request.user, 'artistuser'):
        return redirect('club:artist_dashboard')
    
    artists = get_accessible_artists(request.user)
    teams = get_accessible_teams(request.user)
    stats = {
        'artist_count': artists.count(),
        'team_count': teams.count(),
        'minor_count': sum(1 for a in artists[:500] if a.is_minor),
        'recent_injuries': Injury.objects.filter(artist__in=artists).order_by('-reported_date')[:5],
        'today_attendance': AttendanceRecord.objects.filter(
            session_date=date.today(), artist__in=artists
        ).count(),
    }
    return render(request, 'club/dashboard.html', {'stats': stats})

# --- Artists ---

@login_required
def artist_list(request):
    artists = get_accessible_artists(request.user)
    q = request.GET.get('q', '').strip()
    if q:
        artists = artists.filter(
            Q(legal_first_name__icontains=q) | Q(legal_last_name__icontains=q) | Q(preferred_name__icontains=q)
        )
    team_id = request.GET.get('team')
    if team_id:
        artists = artists.filter(teams__id=team_id)
    log_action(request, AuditAction.READ, 'artist', details={'list': True})
    return render(request, 'club/artist_list.html', {
        'artists': artists,
        'teams': get_accessible_teams(request.user),
        'q': q,
    })


@login_required
def artist_detail(request, pk):
    artist = get_object_or_404(Artist, pk=pk, deleted_at__isnull=True)
    require_artist_access(request.user, artist)
    log_action(request, AuditAction.READ, 'artist', pk)
    guardians = artist.guardian_links.select_related('guardian')
    attendance = artist.attendance_records.select_related('team')[:10]
    injuries = [i for i in artist.injuries.all() if user_can_view_injury(request.user, i)][:10]
    performances = artist.performance_stats.select_related('event', 'team')[:10]
    return render(request, 'club/artist_detail.html', {
        'artist': artist,
        'guardians': guardians,
        'attendance': attendance,
        'injuries': injuries,
        'performances': performances,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def artist_create(request):
    if request.method == 'POST':
        form = ArtistForm(request.POST, user=request.user)
        if form.is_valid():
            artist = form.save(commit=False)
            artist.created_by = request.user
            artist.save()
            form.save_m2m()  # Save teams
            
            # --- Create login account for artist ---
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Auto-generate username if not provided
            if not username:
                username = f"{artist.legal_first_name.lower()}.{artist.legal_last_name.lower()}"
                # Handle duplicate username
                base_username = username
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{counter}"
                    counter += 1
            
            # Auto-generate password if not provided
            if not password:
                password = f"{artist.legal_first_name.lower()}123"
            
            # Create User account
            user = User.objects.create_user(
                username=username,
                password=password,
                first_name=artist.legal_first_name,
                last_name=artist.legal_last_name,
            )
            
            # Link User to Artist
            ArtistUser.objects.create(user=user, artist=artist)
            
            # Create UserProfile with first_login = True (handle if exists)
            profile, created = UserProfile.objects.get_or_create(
                user=user, 
                defaults={'role': 'artist', 'first_login': True}
            )
            if not created and profile.role != 'artist':
                profile.role = 'artist'
                profile.save()

            log_action(request, AuditAction.CREATE, 'artist', artist.pk)
            messages.success(
                request, 
                f'Artist {artist.display_name} created. Login: {username} / Password: {password}'
            )
            return redirect('club:artist_detail', pk=artist.pk)
    else:
        form = ArtistForm(user=request.user)
    
    return render(request, 'club/artist_form.html', {'form': form, 'title': 'Add Artist'})

@login_required
@require_http_methods(['GET', 'POST'])
def artist_edit(request, pk):
    artist = get_object_or_404(Artist, pk=pk, deleted_at__isnull=True)
    require_artist_access(request.user, artist)
    form = ArtistForm(request.POST or None, instance=artist, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        log_action(request, AuditAction.UPDATE, 'artist', pk)
        messages.success(request, 'Artist updated.')
        return redirect('club:artist_detail', pk=pk)
    return render(request, 'club/artist_form.html', {'form': form, 'title': 'Edit Artist', 'artist': artist})


@login_required
@require_POST
def artist_delete(request, pk):
    artist = get_object_or_404(Artist, pk=pk, deleted_at__isnull=True)
    require_artist_access(request.user, artist)
    if not user_is_director(request.user):
        raise PermissionDenied('Only directors can delete artist records.')
    artist.deleted_at = timezone.now()
    artist.save(update_fields=['deleted_at'])
    log_action(request, AuditAction.DELETE, 'artist', pk)
    messages.success(request, 'Artist record archived.')
    return redirect('club:artist_list')


@login_required
@require_http_methods(['GET', 'POST'])
def guardian_add(request, artist_pk):
    artist = get_object_or_404(Artist, pk=artist_pk, deleted_at__isnull=True)
    require_artist_access(request.user, artist)
    if not artist.is_minor:
        messages.warning(request, 'Guardians are typically recorded for minors.')
    form = GuardianForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        guardian = form.save()
        ArtistGuardian.objects.get_or_create(artist=artist, guardian=guardian, defaults={'is_primary': True})
        log_action(request, AuditAction.CREATE, 'guardian', guardian.pk, {'artist': str(artist_pk)})
        messages.success(request, 'Guardian added.')
        return redirect('club:artist_detail', pk=artist_pk)
    return render(request, 'club/guardian_form.html', {'form': form, 'artist': artist})


# --- Teams ---

@login_required
def team_list(request):
    # Check if user is an artist
    if hasattr(request.user, 'artistuser'):
        # Artist sees only their own teams
        artist = request.user.artistuser.artist
        teams = artist.teams.all().annotate(
            artist_count=Count('artists', distinct=True)
        )
    else:
        # Staff sees all accessible teams
        teams = get_accessible_teams(request.user).annotate(
            artist_count=Count('artists', distinct=True)
        )
    
    return render(request, 'club/team_list.html', {'teams': teams})

@login_required
@require_http_methods(['GET', 'POST'])
def team_create(request):
    require_director(request.user)
    form = TeamForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        team = form.save()
        log_action(request, AuditAction.CREATE, 'team', team.pk)
        messages.success(request, f'Team "{team.name}" created.')
        return redirect('club:team_list')
    return render(request, 'club/team_form.html', {'form': form, 'title': 'Add Team'})


# --- Attendance ---

@login_required
def attendance_list(request):
    from django.contrib.auth.models import User
    from django.db.models import Q
    
    # Check if user is an artist
    if hasattr(request.user, 'artistuser'):
        artist = request.user.artistuser.artist
        records = AttendanceRecord.objects.filter(artist=artist).select_related('artist', 'team', 'recorded_by')
        teams = []
        staff_users = []
    else:
        records = AttendanceRecord.objects.filter(
            artist__in=get_accessible_artists(request.user)
        ).select_related('artist', 'team', 'recorded_by')
        teams = get_accessible_teams(request.user)
        
        # Get only directors and coaches (staff with profiles)
        from club.models import UserProfile
        staff_users = User.objects.filter(
            profile__role__in=['director', 'coach']
       ).exclude(artistuser__isnull=False).select_related('profile')
    
    # Apply filters
    artist_name = request.GET.get('artist')
    team_id = request.GET.get('team')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    recorded_by = request.GET.get('recorded_by')
    
    if artist_name:
        records = records.filter(
            Q(artist__legal_first_name__icontains=artist_name) |
            Q(artist__legal_last_name__icontains=artist_name)
        )
    
    if team_id:
        records = records.filter(team_id=team_id)
    
    if from_date:
        records = records.filter(session_date__gte=from_date)
    
    if to_date:
        records = records.filter(session_date__lte=to_date)
    
    if recorded_by:
        records = records.filter(recorded_by_id=recorded_by)
    
    return render(request, 'club/attendance_list.html', {
        'records': records[:500],
        'teams': teams,
        'staff_users': staff_users,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def attendance_create(request):
    form = AttendanceForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        record = form.save(commit=False)
        require_artist_access(request.user, record.artist)
        require_team_access(request.user, record.team)
        record.recorded_by = request.user
        record.save()
        log_action(request, AuditAction.CREATE, 'attendance', record.pk)
        messages.success(request, 'Attendance recorded.')
        return redirect('club:attendance_list')
    return render(request, 'club/attendance_form.html', {'form': form, 'title': 'Record Attendance'})


@login_required
@require_http_methods(['GET', 'POST'])
def attendance_bulk(request):
    form = BulkAttendanceForm(request.POST or None, user=request.user)
    artists_data = []
    if request.method == 'POST' and form.is_valid():
        team = form.cleaned_data['team']
        session_date = form.cleaned_data['session_date']
        require_team_access(request.user, team)
        artists = get_accessible_artists(request.user).filter(teams=team, deleted_at__isnull=True)
        for artist in artists:
            status = request.POST.get(f'status_{artist.pk}', AttendanceStatus.PRESENT)
            AttendanceRecord.objects.update_or_create(
                artist=artist, team=team, session_date=session_date,
                defaults={'status': status, 'recorded_by': request.user},
            )
        log_action(request, AuditAction.CREATE, 'attendance', details={'bulk': True, 'team': str(team.pk)})
        messages.success(request, f'Bulk attendance saved for {artists.count()} artists.')
        return redirect('club:attendance_list')

    if request.method == 'GET' and request.GET.get('team'):
        try:
            team = get_accessible_teams(request.user).get(pk=request.GET['team'])
            session_date = request.GET.get('date', str(date.today()))
            artists_data = list(
                get_accessible_artists(request.user).filter(teams=team, deleted_at__isnull=True)
            )
            form = BulkAttendanceForm(initial={'team': team, 'session_date': session_date}, user=request.user)
        except Team.DoesNotExist:
            pass

    return render(request, 'club/attendance_bulk.html', {
        'form': form, 'artists': artists_data,
    })


# --- Injuries ---

@login_required
def injury_list(request):
    # Check if user is an artist
    if hasattr(request.user, 'artistuser'):
        # Artist sees only their own injuries
        artist = request.user.artistuser.artist
        injuries = Injury.objects.filter(artist=artist).select_related('artist')
        visible = injuries  # Artists can see all their own injuries
    else:
        # Staff sees all accessible artists' injuries
        injuries = Injury.objects.filter(artist__in=get_accessible_artists(request.user)).select_related('artist')
        visible = [i for i in injuries if user_can_view_injury(request.user, i)]
    
    return render(request, 'club/injury_list.html', {'injuries': visible[:100]})

@login_required
@require_http_methods(['GET', 'POST'])
def injury_edit(request, pk):
    injury = get_object_or_404(Injury, pk=pk)
    
    # Only directors and coaches can edit
    if not hasattr(request.user, 'profile') or request.user.profile.role not in ['director', 'coach']:
        raise PermissionDenied('Only directors and coaches can edit injury records.')
    
    form = InjuryForm(request.POST or None, instance=injury, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        log_action(request, AuditAction.UPDATE, 'injury', pk)
        messages.success(request, 'Injury record updated.')
        return redirect('club:injury_list')
    
    return render(request, 'club/injury_form.html', {'form': form, 'title': 'Edit Injury'})

@login_required
@require_http_methods(['GET', 'POST'])
def injury_create(request):
    form = InjuryForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        injury = form.save(commit=False)
        require_artist_access(request.user, injury.artist)
        injury.created_by = request.user
        injury.save()
        log_action(request, AuditAction.CREATE, 'injury', injury.pk)
        messages.success(request, 'Injury record created.')
        return redirect('club:injury_list')
    return render(request, 'club/injury_form.html', {'form': form, 'title': 'Report Injury'})


# --- Performance ---

@login_required
def performance_list(request):
    # Check if user is an artist
    if hasattr(request.user, 'artistuser'):
        # Artist sees only their own performance stats
        artist = request.user.artistuser.artist
        stats = PerformanceStatistic.objects.filter(artist=artist).select_related('artist', 'team', 'event')[:100]
    else:
        # Staff sees all accessible artists
        stats = PerformanceStatistic.objects.filter(
            artist__in=get_accessible_artists(request.user)
        ).select_related('artist', 'team', 'event')[:100]
    
    return render(request, 'club/performance_list.html', {'stats': stats})

@login_required
@require_http_methods(['GET', 'POST'])
def performance_create(request):
    form = PerformanceStatisticForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        stat = form.save(commit=False)
        require_artist_access(request.user, stat.artist)
        if stat.team:
            require_team_access(request.user, stat.team)
        stat.recorded_by = request.user
        stat.save()
        log_action(request, AuditAction.CREATE, 'performance_stat', stat.pk)
        messages.success(request, 'Performance statistic recorded.')
        return redirect('club:performance_list')
    return render(request, 'club/performance_form.html', {'form': form, 'title': 'Add Performance Stat'})

@login_required
@require_http_methods(['GET', 'POST'])
def performance_edit(request, pk):
    stat = get_object_or_404(PerformanceStatistic, pk=pk)
    
    # Directors and coaches can edit
    if not hasattr(request.user, 'profile') or request.user.profile.role not in ['director', 'coach']:
        raise PermissionDenied('Only directors and coaches can edit performance stats.')
    
    form = PerformanceStatisticForm(request.POST or None, instance=stat, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        log_action(request, AuditAction.UPDATE, 'performance_stat', pk)
        messages.success(request, 'Performance statistic updated.')
        return redirect('club:performance_list')
    
    return render(request, 'club/performance_form.html', {'form': form, 'title': 'Edit Performance Stat'})

@login_required
@require_POST
def performance_delete(request, pk):
    stat = get_object_or_404(PerformanceStatistic, pk=pk)
    
    # Only directors can delete
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'director':
        raise PermissionDenied('Only directors can delete performance stats.')
    
    stat.delete()
    log_action(request, AuditAction.DELETE, 'performance_stat', pk)
    messages.success(request, 'Performance statistic deleted.')
    return redirect('club:performance_list')

@login_required
def event_list(request):
    events = PerformanceEvent.objects.all()
    return render(request, 'club/event_list.html', {'events': events})


@login_required
@require_http_methods(['GET', 'POST'])
def event_create(request):
    form = PerformanceEventForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        event = form.save()
        log_action(request, AuditAction.CREATE, 'event', event.pk)
        messages.success(request, 'Event created.')
        return redirect('club:event_list')
    return render(request, 'club/event_form.html', {'form': form, 'title': 'Add Event'})

@login_required
@require_http_methods(['GET', 'POST'])
def event_edit(request, pk):
    event = get_object_or_404(PerformanceEvent, pk=pk)
    
    # Only directors can edit events
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'director':
        raise PermissionDenied('Only directors can edit events.')
    
    form = PerformanceEventForm(request.POST or None, instance=event)
    if request.method == 'POST' and form.is_valid():
        form.save()
        log_action(request, AuditAction.UPDATE, 'event', pk)
        messages.success(request, f'Event "{event.name}" updated.')
        return redirect('club:event_list')
    
    return render(request, 'club/event_form.html', {'form': form, 'title': 'Edit Event'})

@login_required
@require_POST
def event_delete(request, pk):
    event = get_object_or_404(PerformanceEvent, pk=pk)
    
    # Only directors can delete events
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'director':
        raise PermissionDenied('Only directors can delete events.')
    
    event_name = event.name
    event.delete()
    log_action(request, AuditAction.DELETE, 'event', pk)
    messages.success(request, f'Event "{event_name}" deleted.')
    return redirect('club:event_list')

# --- Staff & audit (directors) ---

@login_required
def staff_list(request):
    require_director(request.user)
    
    
    from club.models import UserProfile
    staff_users = User.objects.filter(
        profile__role__in=['director', 'coach']
    ).select_related('profile')
    
    return render(request, 'club/staff_list.html', {'staff': staff_users})

@login_required
@require_http_methods(['GET', 'POST'])
def staff_create(request):
    require_director(request.user)
    form = StaffUserForm(request.POST or None)
    role = request.POST.get('role', Role.COACH)
    
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        password = request.POST.get('password')
        
        if not password:
            form.add_error('password', 'Password is required for new accounts.')
        else:
            user.set_password(password)
            user.save()
            
            # Check if UserProfile already exists
            profile, created = UserProfile.objects.get_or_create(user=user, defaults={'role': role})
            if not created:
                # Update existing profile
                profile.role = role
                profile.save()
            
            log_action(request, AuditAction.CREATE, 'user', user.pk)
            messages.success(request, f'Staff account {user.username} created.')
            return redirect('club:staff_list')
    
    return render(request, 'club/staff_form.html', {'form': form, 'roles': Role.choices, 'title': 'Add Staff'})

@login_required
@require_http_methods(['GET', 'POST'])
def staff_edit(request, pk):
    require_director(request.user)
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        form = StaffUserForm(request.POST, instance=user)
        role = request.POST.get('role')
        password = request.POST.get('password')
        
        if form.is_valid():
            user = form.save(commit=False)
            if password:
                user.set_password(password)
            user.save()
            
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.role = role
            profile.save()
            
            log_action(request, AuditAction.UPDATE, 'user', user.pk)
            messages.success(request, f'Staff account {user.username} updated.')
            return redirect('club:staff_list')
    else:
        form = StaffUserForm(instance=user)
        selected_role = user.profile.role if hasattr(user, 'profile') else Role.COACH
    
    return render(request, 'club/staff_form.html', {
        'form': form, 
        'roles': Role.choices, 
        'title': 'Edit Staff',
        'selected_role': selected_role
    })

@login_required
@require_POST
def staff_delete(request, pk):
    require_director(request.user)
    user = get_object_or_404(User, pk=pk)
    
    # Prevent deleting any director account
    if hasattr(user, 'profile') and user.profile.role == 'director':
        messages.error(request, 'Cannot delete director accounts.')
        return redirect('club:staff_list')
    
    username = user.username
    user.delete()
    log_action(request, AuditAction.DELETE, 'user', pk)
    messages.success(request, f'Staff account {username} deleted.')
    return redirect('club:staff_list')

@login_required
def audit_log_list(request):
    require_director(request.user)
    logs = AuditLog.objects.select_related('actor')[:200]
    return render(request, 'club/audit_list.html', {'logs': logs})

@login_required
def export_audit_csv(request):
    require_director(request.user)
    import csv
    from .models import AuditLog
    
    logs = AuditLog.objects.select_related('actor').order_by('-created_at')[:500]
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="audit_log_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Time', 'Actor', 'Action', 'Resource Type', 'Resource ID', 'IP Address', 'Details'])
    
    for log in logs:
        writer.writerow([
            log.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            log.actor.username if log.actor else 'System',
            log.action,
            log.resource_type,
            log.resource_id,
            log.ip_address or '',
            log.details
        ])
    
    log_action(request, AuditAction.EXPORT, 'audit_log', details={'count': logs.count()})
    return response

@login_required
def artist_dashboard(request):
    # Check if logged-in user is an artist
    if not hasattr(request.user, 'artistuser'):
        messages.error(request, 'Access denied. Artist only area.')
        return redirect('club:dashboard')
    
    artist = request.user.artistuser.artist
    
    context = {
        'artist': artist,
        'recent_attendance': artist.attendance_records.order_by('-session_date')[:10],
        'recent_injuries': artist.injuries.order_by('-reported_date')[:5],
        'recent_performances': artist.performance_stats.order_by('-recorded_at')[:5],
    }
    return render(request, 'club/artist_dashboard.html', context)

@login_required
def artist_profile(request):
    # Check if logged-in user is an artist
    if not hasattr(request.user, 'artistuser'):
        messages.error(request, 'Access denied. Artist only area.')
        return redirect('club:dashboard')
    
    artist = request.user.artistuser.artist
    
    context = {
        'artist': artist,
        'guardians': artist.guardian_links.select_related('guardian'),
        'teams': artist.teams.all(),
    }
    return render(request, 'club/artist_profile.html', context)

@login_required
def export_artists_csv(request):
    require_director(request.user)
    import csv
    artists = get_accessible_artists(request.user)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="artists_export.csv"'
    writer = csv.writer(response)
    writer.writerow(['ID', 'Name', 'DOB', 'Age', 'Status', 'Minor', 'Emergency Contact'])
    for a in artists:
        writer.writerow([
            a.pk, a.display_name, a.date_of_birth, a.age, a.status,
            'Yes' if a.is_minor else 'No', a.emergency_contact_name,
        ])
    log_action(request, AuditAction.EXPORT, 'artist', details={'count': artists.count()})
    return response

# List view - all roles can view
@login_required
def timetable_pdf_list(request):
    timetables = TimetablePDF.objects.filter(is_active=True).order_by('-uploaded_at')
    return render(request, 'club/timetable_pdf_list.html', {'timetables': timetables})

# Upload view - directors only
@login_required
@require_http_methods(['GET', 'POST'])
def timetable_pdf_upload(request):
    require_director(request.user)
    
    if request.method == 'POST':
        form = TimetablePDFForm(request.POST, request.FILES)
        if form.is_valid():
            timetable = form.save(commit=False)
            timetable.uploaded_by = request.user
            timetable.save()
            messages.success(request, 'Timetable PDF uploaded successfully.')
            return redirect('club:timetable_pdf_list')
    else:
        form = TimetablePDFForm()
    
    return render(request, 'club/timetable_pdf_form.html', {'form': form, 'title': 'Upload Timetable'})

# Delete view - directors only
@login_required
@require_POST
def timetable_pdf_delete(request, pk):
    require_director(request.user)
    timetable = get_object_or_404(TimetablePDF, pk=pk)
    timetable.delete()
    messages.success(request, 'Timetable PDF deleted.')
    return redirect('club:timetable_pdf_list')