"""Seed demo data for development and assessment."""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from club.models import (
    Artist,
    ArtistTeamAssignment,
    AttendanceRecord,
    AttendanceStatus,
    Injury,
    InjurySeverity,
    PerformanceEvent,
    PerformanceStatistic,
    Role,
    Team,
    TeamMembership,
    UserProfile,
)


class Command(BaseCommand):
    help = 'Load demonstration teams, artists, and staff accounts'

    def handle(self, *args, **options):
        director, created = User.objects.get_or_create(
            username='director',
            defaults={'email': 'director@danceclub.local', 'first_name': 'Alex', 'last_name': 'Director'},
        )
        if created:
            director.set_password('Coach123!')
            director.save()
        director.profile.role = Role.DIRECTOR
        director.profile.save()

        coach, created = User.objects.get_or_create(
            username='coach1',
            defaults={'email': 'coach@danceclub.local', 'first_name': 'Sam', 'last_name': 'Coach'},
        )
        if created:
            coach.set_password('Coach123!')
            coach.save()
        coach.profile.role = Role.COACH
        coach.profile.save()

        junior, _ = Team.objects.get_or_create(name='Junior Ensemble', defaults={'season': '2025-26'})
        senior, _ = Team.objects.get_or_create(name='Senior Company', defaults={'season': '2025-26'})

        TeamMembership.objects.get_or_create(user=coach, team=junior)
        TeamMembership.objects.get_or_create(user=coach, team=senior)

        artists_data = [
            ('Mia', 'Chen', date(2014, 3, 12), junior, True),
            ('James', 'Wilson', date(2010, 7, 22), junior, True),
            ('Elena', 'Russo', date(1998, 11, 5), senior, False),
            ('David', 'Okonkwo', date(1985, 1, 30), senior, False),
        ]

        for first, last, dob, team, is_minor in artists_data:
            artist, created = Artist.objects.get_or_create(
                legal_first_name=first,
                legal_last_name=last,
                date_of_birth=dob,
                defaults={
                    'emergency_contact_name': f'{last} Family',
                    'emergency_contact_phone': '07700900000',
                    'data_consent': True,
                    'photo_consent': not is_minor,
                    'created_by': director,
                },
            )
            if created:
                ArtistTeamAssignment.objects.get_or_create(artist=artist, team=team)
                AttendanceRecord.objects.get_or_create(
                    artist=artist,
                    team=team,
                    session_date=date.today() - timedelta(days=1),
                    defaults={'status': AttendanceStatus.PRESENT, 'recorded_by': coach},
                )

        if not Injury.objects.exists():
            child = Artist.objects.filter(legal_last_name='Chen').first()
            if child:
                Injury.objects.create(
                    artist=child,
                    reported_date=date.today() - timedelta(days=14),
                    injury_type='Ankle sprain',
                    body_area='Left ankle',
                    severity=InjurySeverity.MINOR,
                    description='Twisted during rehearsal.',
                    created_by=coach,
                )

        event, _ = PerformanceEvent.objects.get_or_create(
            name='Regional Championships',
            defaults={'event_date': date.today() + timedelta(days=30), 'location': 'City Theatre'},
        )

        adult = Artist.objects.filter(legal_last_name='Russo').first()
        if adult and not PerformanceStatistic.objects.filter(artist=adult).exists():
            PerformanceStatistic.objects.create(
                artist=adult,
                team=senior,
                event=event,
                metric_name='Technical Score',
                metric_value=8.5,
                unit='/10',
                recorded_by=coach,
            )

        self.stdout.write(self.style.SUCCESS('Demo data loaded.'))
        self.stdout.write('  director / Coach123!')
        self.stdout.write('  coach1   / Coach123!')
