from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User, Category, Genre, Language, Venue, Screen,
    Event, Show, SeatCategory, Seat, Booking, Ticket
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User Admin"""
    list_display = ['username', 'email', 'role', 'approval_status', 'city', 'is_email_verified']
    list_filter = ['role', 'approval_status', 'is_email_verified', 'is_staff']
    search_fields = ['username', 'email', 'organization_name']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'city', 'phone', 'organization_name', 'venue_address')
        }),
        ('Approval', {
            'fields': ('approval_status', 'is_email_verified')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'city', 'phone', 'organization_name', 'venue_address')
        }),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'slug']
    list_filter = ['category']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ['name', 'code']
    search_fields = ['name', 'code']


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'owner', 'approval_status', 'is_active', 'created_at']
    list_filter = ['approval_status', 'is_active', 'city']
    search_fields = ['name', 'city', 'owner__username']
    raw_id_fields = ['owner']


@admin.register(Screen)
class ScreenAdmin(admin.ModelAdmin):
    list_display = ['name', 'venue', 'screen_type', 'total_seats', 'is_active']
    list_filter = ['screen_type', 'is_active']
    search_fields = ['name', 'venue__name']
    raw_id_fields = ['venue']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'organizer', 'duration_minutes', 'is_featured', 'approval_status', 'created_at']
    list_filter = ['category', 'approval_status', 'is_featured']
    search_fields = ['title', 'organizer__username']
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ['genres', 'languages']
    raw_id_fields = ['organizer']


@admin.register(Show)
class ShowAdmin(admin.ModelAdmin):
    list_display = ['event', 'venue', 'screen', 'show_date', 'show_time', 'base_price', 'is_active']
    list_filter = ['is_active', 'show_date']
    search_fields = ['event__title', 'venue__name']
    raw_id_fields = ['event', 'venue', 'screen']
    date_hierarchy = 'show_date'


@admin.register(SeatCategory)
class SeatCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'color_code', 'display_order']
    list_editable = ['display_order']


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ['show', 'row', 'seat_number', 'category', 'price', 'is_available', 'is_blocked']
    list_filter = ['is_available', 'is_blocked', 'category']
    search_fields = ['show__event__title', 'row']
    raw_id_fields = ['show', 'locked_by']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_id', 'user', 'show', 'total_amount', 'booking_status', 'payment_status', 'booking_date']
    list_filter = ['booking_status', 'payment_status', 'payment_method']
    search_fields = ['booking_id', 'user__username', 'payment_id']
    raw_id_fields = ['user', 'show']
    date_hierarchy = 'booking_date'
    readonly_fields = ['booking_id', 'created_at', 'updated_at']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['ticket_number', 'booking', 'seat', 'price', 'is_scanned', 'scanned_at']
    list_filter = ['is_scanned']
    search_fields = ['ticket_number', 'qr_code', 'booking__booking_id']
    raw_id_fields = ['booking', 'seat', 'scanned_by']
    readonly_fields = ['ticket_number', 'qr_code', 'created_at']
