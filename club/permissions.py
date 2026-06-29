"""
Role-based and team-scoped access control.
Directors: full access. Coaches: team-scoped read/write.
"""
from django.core.exceptions import PermissionDenied

from .models import Artist, Injury, InjuryVisibility, Role, Team, TeamMembership


def get_user_profile(user):
    if not user.is_authenticated:
        return None
    return getattr(user, 'profile', None)


def user_is_director(user):
    profile = get_user_profile(user)
    return profile and profile.is_director


def get_coach_team_ids(user):
    return set(
        TeamMembership.objects.filter(
            user=user, left_at__isnull=True, team__is_active=True
        ).values_list('team_id', flat=True)
    )


def get_accessible_teams(user):
    if user_is_director(user):
        return Team.objects.filter(is_active=True)
    return Team.objects.filter(
        id__in=get_coach_team_ids(user), is_active=True
    )


def get_accessible_artists(user):
    qs = Artist.objects.filter(deleted_at__isnull=True)
    if user_is_director(user):
        return qs
    team_ids = get_coach_team_ids(user)
    return qs.filter(teams__id__in=team_ids).distinct()


def user_can_access_artist(user, artist):
    if user_is_director(user):
        return True
    team_ids = get_coach_team_ids(user)
    return artist.teams.filter(id__in=team_ids).exists()


def user_can_access_team(user, team):
    if user_is_director(user):
        return True
    return team.id in get_coach_team_ids(user)


def user_can_view_injury(user, injury):
    if user_is_director(user):
        return True
    if injury.visibility == InjuryVisibility.DIRECTORS_ONLY:
        return False
    return user_can_access_artist(user, injury.artist)


def require_director(user):
    if not user_is_director(user):
        raise PermissionDenied('Director access required.')


def require_artist_access(user, artist):
    if not user_can_access_artist(user, artist):
        raise PermissionDenied('You do not have access to this artist.')


def require_team_access(user, team):
    if not user_can_access_team(user, team):
        raise PermissionDenied('You do not have access to this team.')
