from django.urls import path

from . import views

app_name = 'club'

urlpatterns = [
    path('', views.welcome, name='welcome'), 
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('artist/dashboard/', views.artist_dashboard, name='artist_dashboard'),
    path('artist/profile/', views.artist_profile, name='artist_profile'),
    path('force-password-change/', views.force_password_change, name='force_password_change'),
    path('toggle-2fa/', views.toggle_2fa, name='toggle_2fa'),
    
    path('artists/', views.artist_list, name='artist_list'),
    path('artists/new/', views.artist_create, name='artist_create'),
    path('artists/<uuid:pk>/', views.artist_detail, name='artist_detail'),
    path('artists/<uuid:pk>/edit/', views.artist_edit, name='artist_edit'),
    path('artists/<uuid:pk>/delete/', views.artist_delete, name='artist_delete'),
    path('artists/<uuid:artist_pk>/guardian/', views.guardian_add, name='guardian_add'),

    path('teams/', views.team_list, name='team_list'),
    path('teams/new/', views.team_create, name='team_create'),

    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/new/', views.attendance_create, name='attendance_create'),
    path('attendance/bulk/', views.attendance_bulk, name='attendance_bulk'),

    path('injuries/', views.injury_list, name='injury_list'),
    path('injuries/new/', views.injury_create, name='injury_create'),
    path('injuries/<uuid:pk>/edit/', views.injury_edit, name='injury_edit'),
    
    path('performance/', views.performance_list, name='performance_list'),
    path('performance/new/', views.performance_create, name='performance_create'),
    path('performance/<uuid:pk>/edit/', views.performance_edit, name='performance_edit'),
    path('performance/<uuid:pk>/delete/', views.performance_delete, name='performance_delete'),
    
    path('events/', views.event_list, name='event_list'),
    path('events/new/', views.event_create, name='event_create'),
    path('events/<uuid:pk>/edit/', views.event_edit, name='event_edit'),
    path('events/<uuid:pk>/delete/', views.event_delete, name='event_delete'),

    path('staff/', views.staff_list, name='staff_list'),
    path('staff/new/', views.staff_create, name='staff_create'),
    path('staff/<int:pk>/edit/', views.staff_edit, name='staff_edit'),
    path('staff/<int:pk>/delete/', views.staff_delete, name='staff_delete'),
    
    path('audit/', views.audit_log_list, name='audit_list'),
    path('export/audit/', views.export_audit_csv, name='export_audit_csv'),
    path('export/artists/', views.export_artists_csv, name='export_artists'),
    
    path('timetable/', views.timetable_pdf_list, name='timetable_pdf_list'),
    path('timetable/upload/', views.timetable_pdf_upload, name='timetable_pdf_upload'),
    path('timetable/<uuid:pk>/delete/', views.timetable_pdf_delete, name='timetable_pdf_delete'),
]
