from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from club.models import Artist, validate_artist_age


class ArtistAgeValidationTests(TestCase):
    def test_age_within_range_valid(self):
        validate_artist_age(date(2015, 1, 1))

    def test_age_too_young_raises(self):
        with self.assertRaises(ValidationError):
            validate_artist_age(date.today().replace(year=date.today().year - 5))

    def test_age_too_old_raises(self):
        with self.assertRaises(ValidationError):
            validate_artist_age(date(1940, 1, 1))

    def test_minor_requires_consent(self):
        artist = Artist(
            legal_first_name='Test',
            legal_last_name='Child',
            date_of_birth=date(2016, 6, 1),
            emergency_contact_name='Parent',
            emergency_contact_phone='07700000000',
            data_consent=False,
        )
        with self.assertRaises(ValidationError):
            artist.full_clean()
