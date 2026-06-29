# Formal Methods in the SDLC — Dance Club Management System

This document shows how formal methods support specification, design, implementation, and testing.

## 1. Requirements (Z-style invariant)

Let `A` be the set of artists, `age(a)` the age derived from date of birth.

```
INV_ARTIST_AGE == forall a in A @ 7 <= age(a) <= 70
INV_MINOR_CONSENT == forall a in A @ (age(a) < 18 => data_consent(a) = true)
```

Implemented in `club/models.py` via `validate_artist_age()` and `Artist.clean()`.

## 2. Design (State machine — session lifecycle)

```
States: {Anonymous, Authenticated, Expired}

Anonymous --login(success)--> Authenticated
Anonymous --login(fail)--> Anonymous
Authenticated --activity--> Authenticated
Authenticated --timeout--> Expired
Expired --redirect--> Anonymous
```

Implemented in `club/middleware.SessionTimeoutMiddleware` and Django session settings.

## 3. Access control (Pre/post conditions)

Operation: `read_artist(user, artist_id)`

```
PRE:  user.authenticated = true
POST: (user.role = director => record returned)
   \/ (user.role = coach => artist assigned to team in user.teams)
```

Implemented in `club/permissions.py` (`user_can_access_artist`, `require_artist_access`).

## 4. Implementation (Hoare-style for attendance write)

```
{ team in accessible_teams(user) and artist in accessible_artists(user) }
  attendance_create(user, artist, team, date, status)
{ AttendanceRecord exists(artist, team, date) and recorded_by = user }
```

Implemented in `club/views.attendance_create`.

## 5. Testing (Property-based mapping)

| Formal property | Test case |
|-----------------|-----------|
| INV_ARTIST_AGE | `test_age_too_young_raises`, `test_age_too_old_raises` |
| INV_MINOR_CONSENT | `test_minor_requires_consent` |
| Access POST coach | `test_coach_cannot_view_other_team_artist` |
| Audit on login | `test_successful_login_creates_audit_entry` |

See `club/tests/`.

## 6. Alloy-style scope constraint (conceptual)

Facts:
- Each `Coach` is linked to one or more `Team` via `TeamMembership`.
- Each `AttendanceRecord` references exactly one `(artist, team, date)` tuple (unique constraint).

These are enforced at the database layer in Django models.
