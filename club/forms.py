from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User

from .models import (
    Artist,
    AttendanceRecord,
    Guardian,
    Injury,
    InjuryVisibility,
    PerformanceEvent,
    PerformanceStatistic,
    Role,
    Team,
    TeamMembership,
    TimetablePDF,
)
from .permissions import get_accessible_teams


class SecureLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'current-password'})
    )


class StaffUserForm(forms.ModelForm):
    role = forms.ChoiceField(choices=Role.choices, widget=forms.Select(attrs={'class': 'form-control'}))
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Leave blank to keep current password.',
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ['name', 'season', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'season': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ArtistForm(forms.ModelForm):
    teams = forms.ModelMultipleChoiceField(
        queryset=Team.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )
    username = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Leave blank to auto-generate'})
    )
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Leave blank to use default: firstname123'
    )
    

    class Meta:
        model = Artist
        fields = [
            'legal_first_name', 'legal_last_name', 'preferred_name', 'date_of_birth',
            'gender', 'emergency_contact_name', 'emergency_contact_phone',
            'medical_notes', 'photo_consent', 'data_consent', 'status', 'teams','username','password',
        ]
        widgets = {
            'legal_first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'legal_last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'preferred_name': forms.TextInput(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'medical_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'photo_consent': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'data_consent': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['teams'].queryset = get_accessible_teams(user)

        def clean(self):
            cleaned_data = super().clean()
            # Remove teams from validation since it's many-to-many
            teams_value = cleaned_data.pop('teams', None)
            instance = self.instance if self.instance.pk else Artist()
            # Skip teams field
            for field, value in cleaned_data.items():
                setattr(instance, field, value)
            instance.full_clean()
            # Restore teams for later processing
            if teams_value is not None:
                cleaned_data['teams'] = teams_value
            return cleaned_data


class GuardianForm(forms.ModelForm):
    class Meta:
        model = Guardian
        fields = ['first_name', 'last_name', 'email', 'phone', 'relationship']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'relationship': forms.TextInput(attrs={'class': 'form-control'}),
        }


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = AttendanceRecord
        fields = ['artist', 'team', 'session_date', 'status', 'notes']
        widgets = {
            'artist': forms.Select(attrs={'class': 'form-control'}),
            'team': forms.Select(attrs={'class': 'form-control'}),
            'session_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        from .permissions import get_accessible_artists
        if user:
            self.fields['artist'].queryset = get_accessible_artists(user)
            self.fields['team'].queryset = get_accessible_teams(user)


class BulkAttendanceForm(forms.Form):
    team = forms.ModelChoiceField(queryset=Team.objects.none(), widget=forms.Select(attrs={'class': 'form-control'}))
    session_date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['team'].queryset = get_accessible_teams(user)


class InjuryForm(forms.ModelForm):
    class Meta:
        model = Injury
        fields = [
            'artist', 'reported_date', 'injury_type', 'body_area', 'severity',
            'description', 'treatment_notes', 'return_to_activity_date',
            'cleared_by_medical', 'visibility',
        ]
        widgets = {
            'artist': forms.Select(attrs={'class': 'form-control'}),
            'reported_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'injury_type': forms.TextInput(attrs={'class': 'form-control'}),
            'body_area': forms.TextInput(attrs={'class': 'form-control'}),
            'severity': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'treatment_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'return_to_activity_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cleared_by_medical': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'visibility': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        from .permissions import get_accessible_artists, user_is_director
        if user:
            self.fields['artist'].queryset = get_accessible_artists(user)
            if not user_is_director(user):
                self.fields['visibility'].choices = [
                    (InjuryVisibility.COACHES, 'Coaches & Directors'),
                ]


class PerformanceEventForm(forms.ModelForm):
    class Meta:
        model = PerformanceEvent
        fields = ['name', 'event_date', 'location']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'event_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
        }


class PerformanceStatisticForm(forms.ModelForm):
    class Meta:
        model = PerformanceStatistic
        fields = ['artist', 'team', 'event', 'metric_name', 'metric_value', 'unit', 'notes']
        widgets = {
            'artist': forms.Select(attrs={'class': 'form-control'}),
            'team': forms.Select(attrs={'class': 'form-control'}),
            'event': forms.Select(attrs={'class': 'form-control'}),
            'metric_name': forms.TextInput(attrs={'class': 'form-control'}),
            'metric_value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'unit': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        from .permissions import get_accessible_artists
        if user:
            self.fields['artist'].queryset = get_accessible_artists(user)
            self.fields['team'].queryset = get_accessible_teams(user)


class TeamMembershipForm(forms.ModelForm):
    class Meta:
        model = TeamMembership
        fields = ['user', 'team', 'is_head_coach']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-control'}),
            'team': forms.Select(attrs={'class': 'form-control'}),
            'is_head_coach': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class TimetablePDFForm(forms.ModelForm):
    class Meta:
        model = TimetablePDF
        fields = ['title', 'pdf_file', 'version', 'description', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'pdf_file': forms.FileInput(attrs={'class': 'form-control'}),
            'version': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }