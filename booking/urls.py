from django.urls import path
from . import views

app_name = 'booking'

urlpatterns = [
    # ========== AUTHENTICATION ==========
    path('register/customer/', views.customer_register, name='customer_register'),
    path('register/organizer/', views.organizer_register, name='organizer_register'),
    path('register/theatre/', views.theatre_owner_register, name='theatre_register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('password-reset/', views.password_reset_request, name='password_reset'),
    
    # ========== PUBLIC VIEWS ==========
    path('', views.homepage, name='homepage'),
    path('events/', views.event_list, name='event_list'),
    path('events/<slug:slug>/', views.event_detail, name='event_detail'),
    path('search/', views.search_events, name='search'),
    path('select-city/', views.select_city, name='select_city'),
    
    # ========== BOOKING FLOW ==========
    path('show/<int:show_id>/', views.show_detail, name='show_detail'),
    path('show/<int:show_id>/seats/', views.seat_selection, name='seat_selection'),
    path('show/<int:show_id>/checkout/', views.checkout, name='checkout'),
    path('show/<int:show_id>/payment/', views.process_payment, name='process_payment'),
    path('booking/<str:booking_id>/confirmation/', views.booking_confirmation, name='booking_confirmation'),
    path('booking/<str:booking_id>/ticket/', views.view_ticket, name='view_ticket'),
    
    # ========== API ENDPOINTS ==========
    path('api/seats/lock/', views.api_lock_seats, name='api_lock_seats'),
    path('api/seats/unlock/', views.api_unlock_seats, name='api_unlock_seats'),
    path('api/seats/<int:show_id>/availability/', views.api_check_seat_availability, name='api_seat_availability'),
    path('api/search/autocomplete/', views.api_search_autocomplete, name='api_search_autocomplete'),
    
    # ========== CUSTOMER DASHBOARD ==========
    path('dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('dashboard/bookings/', views.customer_bookings, name='customer_bookings'),
    path('dashboard/profile/', views.customer_profile, name='customer_profile'),
    
    # ========== ORGANIZER/THEATRE DASHBOARD ==========
    path('organizer/', views.organizer_dashboard, name='organizer_dashboard'),
    
    # Events Management
    path('organizer/events/', views.organizer_events, name='organizer_events'),
    path('organizer/events/create/', views.create_event, name='create_event'),
    path('organizer/events/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('organizer/events/<int:event_id>/delete/', views.delete_event, name='delete_event'),
    
    # Venues Management
    path('organizer/venues/', views.organizer_venues, name='organizer_venues'),
    path('organizer/venues/create/', views.create_venue, name='create_venue'),
    path('organizer/venues/<int:venue_id>/edit/', views.edit_venue, name='edit_venue'),
    path('organizer/venues/<int:venue_id>/screens/', views.venue_screens, name='venue_screens'),
    
    # Shows Management
    path('organizer/shows/', views.organizer_shows, name='organizer_shows'),
    path('organizer/shows/create/', views.create_show, name='create_show'),
    path('organizer/shows/<int:show_id>/edit/', views.edit_show, name='edit_show'),
    path('organizer/shows/<int:show_id>/bookings/', views.show_bookings, name='show_bookings'),
    
    # Analytics
    path('organizer/analytics/', views.organizer_analytics, name='organizer_analytics'),
    
    # ========== ADMIN DASHBOARD ==========
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    
    # User Management
    path('admin-panel/users/', views.admin_users, name='admin_users'),
    path('admin-panel/users/<int:user_id>/', views.admin_user_detail, name='admin_user_detail'),
    path('admin-panel/users/<int:user_id>/block/', views.admin_block_user, name='admin_block_user'),
    
    # Approval Workflows
    path('admin-panel/pending-organizers/', views.admin_pending_organizers, name='admin_pending_organizers'),
    path('admin-panel/organizers/<int:user_id>/approve/', views.admin_approve_organizer, name='admin_approve_organizer'),
    path('admin-panel/pending-events/', views.admin_pending_events, name='admin_pending_events'),
    path('admin-panel/events/<int:event_id>/approve/', views.admin_approve_event, name='admin_approve_event'),
    path('admin-panel/pending-venues/', views.admin_pending_venues, name='admin_pending_venues'),
    path('admin-panel/venues/<int:venue_id>/approve/', views.admin_approve_venue, name='admin_approve_venue'),
    
    # Content Management
    path('admin-panel/categories/', views.admin_categories, name='admin_categories'),
    path('admin-panel/genres/', views.admin_genres, name='admin_genres'),
    path('admin-panel/languages/', views.admin_languages, name='admin_languages'),
    
    # Reports
    path('admin-panel/reports/', views.admin_reports, name='admin_reports'),
]
