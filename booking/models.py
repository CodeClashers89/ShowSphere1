from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
from datetime import timedelta
from django.utils import timezone


class User(AbstractUser):
    """
    Custom User model supporting multiple roles with approval workflow
    """
    ROLE_CHOICES = [
        ('CUSTOMER', 'Customer'),
        ('ORGANIZER', 'Event Organizer'),
        ('THEATRE_OWNER', 'Theatre Owner'),
        ('ADMIN', 'Admin'),
    ]
    
    APPROVAL_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('SUSPENDED', 'Suspended'),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='CUSTOMER'
    )
    city = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    
    # For Event Organizers and Theatre Owners
    organization_name = models.CharField(max_length=255, blank=True)
    venue_address = models.TextField(blank=True)
    
    # Approval workflow
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='APPROVED'  # Customers are auto-approved
    )
    
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def is_organizer(self):
        return self.role == 'ORGANIZER'
    
    def is_theatre_owner(self):
        return self.role == 'THEATRE_OWNER'
    
    def is_approved(self):
        return self.approval_status == 'APPROVED'
    
    def requires_approval(self):
        return self.role in ['ORGANIZER', 'THEATRE_OWNER']
    
    def save(self, *args, **kwargs):
        # Set approval status based on role
        if self.role == 'CUSTOMER':
            self.approval_status = 'APPROVED'
        elif self.role in ['ORGANIZER', 'THEATRE_OWNER'] and not self.pk:
            self.approval_status = 'PENDING'
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']


class Category(models.Model):
    """
    Event categories like Movies, Concerts, Sports, Comedy, Shows
    """
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    icon = models.ImageField(upload_to='categories/', blank=True, null=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']


class Genre(models.Model):
    """
    Genres within categories (Action, Drama, Rock, Jazz, etc.)
    """
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='genres'
    )
    description = models.TextField(blank=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.category.slug}-{self.name}")
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.name} ({self.category.name})"
    
    class Meta:
        verbose_name = 'Genre'
        verbose_name_plural = 'Genres'
        unique_together = ['category', 'name']
        ordering = ['category', 'name']


class Language(models.Model):
    """
    Supported languages for events and movies
    """
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)  # en, hi, ta, etc.
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Language'
        verbose_name_plural = 'Languages'
        ordering = ['name']


class Venue(models.Model):
    """
    Physical venues/theatres where events take place
    """
    APPROVAL_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    name = models.CharField(max_length=255)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='venues',
        limit_choices_to={'role__in': ['ORGANIZER', 'THEATRE_OWNER']}
    )
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    
    # Location for mapping
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        blank=True,
        null=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        blank=True,
        null=True
    )
    
    facilities = models.TextField(
        blank=True,
        help_text="Parking, Food Court, etc."
    )
    
    is_active = models.BooleanField(default=True)
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='PENDING'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.city}"
    
    class Meta:
        verbose_name = 'Venue'
        verbose_name_plural = 'Venues'
        ordering = ['city', 'name']
        indexes = [
            models.Index(fields=['city', 'approval_status']),
        ]


class Screen(models.Model):
    """
    Screens/Halls within a venue
    """
    SCREEN_TYPE_CHOICES = [
        ('2D', '2D'),
        ('3D', '3D'),
        ('IMAX', 'IMAX'),
        ('4DX', '4DX'),
        ('DOLBY_ATMOS', 'Dolby Atmos'),
        ('STANDARD', 'Standard'),
    ]
    
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='screens'
    )
    name = models.CharField(max_length=100)  # Screen 1, Hall A, etc.
    total_seats = models.PositiveIntegerField()
    total_rows = models.PositiveIntegerField()
    seats_per_row = models.PositiveIntegerField()
    screen_type = models.CharField(
        max_length=20,
        choices=SCREEN_TYPE_CHOICES,
        default='STANDARD'
    )
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.venue.name} - {self.name}"
    
    class Meta:
        verbose_name = 'Screen'
        verbose_name_plural = 'Screens'
        unique_together = ['venue', 'name']
        ordering = ['venue', 'name']


class Event(models.Model):
    """
    Movies and Events that can be booked
    """
    APPROVAL_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    AGE_RATING_CHOICES = [
        ('U', 'U - Universal'),
        ('UA', 'UA - Parental Guidance'),
        ('A', 'A - Adults Only'),
        ('S', 'S - Restricted'),
    ]
    
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='events'
    )
    genres = models.ManyToManyField(Genre, related_name='events')
    languages = models.ManyToManyField(Language, related_name='events')
    organizer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='events',
        limit_choices_to={'role__in': ['ORGANIZER', 'THEATRE_OWNER']}
    )
    
    duration_minutes = models.PositiveIntegerField(
        help_text="Duration in minutes"
    )
    poster = models.ImageField(upload_to='posters/', blank=True, null=True)
    trailer_url = models.URLField(
        blank=True,
        help_text="YouTube video URL"
    )
    age_rating = models.CharField(
        max_length=5,
        choices=AGE_RATING_CHOICES,
        default='U'
    )
    
    is_featured = models.BooleanField(
        default=False,
        help_text="Show on homepage as trending"
    )
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='PENDING'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    def get_upcoming_shows(self):
        return self.shows.filter(
            show_date__gte=timezone.now().date(),
            is_active=True
        ).order_by('show_date', 'show_time')
    
    def average_price(self):
        from django.db.models import Avg
        return self.shows.aggregate(Avg('base_price'))['base_price__avg']
    
    def __str__(self):
        return self.title
    
    class Meta:
        verbose_name = 'Event'
        verbose_name_plural = 'Events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', 'approval_status']),
            models.Index(fields=['is_featured', 'approval_status']),
        ]


class Show(models.Model):
    """
    Specific showings/screenings of events
    """
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='shows'
    )
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='shows'
    )
    screen = models.ForeignKey(
        Screen,
        on_delete=models.CASCADE,
        related_name='shows',
        blank=True,
        null=True,
        help_text="Optional for non-theatre events"
    )
    
    show_date = models.DateField()
    show_time = models.TimeField()
    end_time = models.TimeField(blank=True, null=True)
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def available_seats_count(self):
        return self.seats.filter(is_available=True, is_blocked=False).count()
    
    def is_booking_open(self):
        from django.utils import timezone
        show_datetime = timezone.datetime.combine(self.show_date, self.show_time)
        return self.is_active and show_datetime > timezone.now()
    
    def __str__(self):
        return f"{self.event.title} - {self.venue.name} - {self.show_date} {self.show_time}"
    
    class Meta:
        verbose_name = 'Show'
        verbose_name_plural = 'Shows'
        ordering = ['show_date', 'show_time']
        indexes = [
            models.Index(fields=['event', 'show_date']),
            models.Index(fields=['venue', 'show_date']),
        ]


class SeatCategory(models.Model):
    """
    Seat categories like Silver, Gold, Premium, VIP
    """
    name = models.CharField(max_length=100, unique=True)
    color_code = models.CharField(
        max_length=7,
        help_text="Hex color code for UI (e.g., #FF5733)"
    )
    description = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Seat Category'
        verbose_name_plural = 'Seat Categories'
        ordering = ['display_order', 'name']


class Seat(models.Model):
    """
    Individual seats for shows
    """
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='seats'
    )
    row = models.CharField(max_length=5)  # A, B, C, etc.
    seat_number = models.PositiveIntegerField()
    category = models.ForeignKey(
        SeatCategory,
        on_delete=models.PROTECT,
        related_name='seats'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    is_available = models.BooleanField(default=True)
    is_blocked = models.BooleanField(
        default=False,
        help_text="Blocked for maintenance or other reasons"
    )
    
    # Seat locking during booking
    locked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='locked_seats'
    )
    locked_until = models.DateTimeField(null=True, blank=True)
    
    def lock(self, user, minutes=15):
        """Lock seat for a user during booking"""
        self.locked_by = user
        self.locked_until = timezone.now() + timedelta(minutes=minutes)
        self.save()
    
    def unlock(self):
        """Unlock seat"""
        self.locked_by = None
        self.locked_until = None
        self.save()
    
    def is_locked(self):
        """Check if seat is currently locked"""
        if self.locked_until and self.locked_by:
            return timezone.now() < self.locked_until
        return False
    
    def __str__(self):
        return f"{self.show} - {self.row}{self.seat_number}"
    
    class Meta:
        verbose_name = 'Seat'
        verbose_name_plural = 'Seats'
        unique_together = ['show', 'row', 'seat_number']
        ordering = ['show', 'row', 'seat_number']


class Booking(models.Model):
    """
    Customer bookings
    """
    BOOKING_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('WALLET', 'Wallet'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings'
    )
    show = models.ForeignKey(
        Show,
        on_delete=models.CASCADE,
        related_name='bookings'
    )
    booking_id = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )
    
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    booking_status = models.CharField(
        max_length=20,
        choices=BOOKING_STATUS_CHOICES,
        default='PENDING'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        blank=True
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='PENDING'
    )
    payment_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="Transaction reference from payment gateway"
    )
    
    booking_date = models.DateTimeField(auto_now_add=True)
    seats_locked_until = models.DateTimeField(
        blank=True,
        null=True,
        help_text="15-minute lock during booking process"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.booking_id:
            self.booking_id = f"BK{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    
    def generate_qr_codes(self):
        """Generate QR codes for all tickets in this booking"""
        for ticket in self.tickets.all():
            if not ticket.qr_code:
                ticket.qr_code = f"{ticket.ticket_number}_{uuid.uuid4().hex[:8]}"
                ticket.save()
    
    def __str__(self):
        return f"{self.booking_id} - {self.user.username}"
    
    class Meta:
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
        ordering = ['-booking_date']
        indexes = [
            models.Index(fields=['user', 'booking_status']),
            models.Index(fields=['booking_date']),
        ]


class Ticket(models.Model):
    """
    Individual tickets within a booking
    """
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='tickets'
    )
    seat = models.ForeignKey(
        Seat,
        on_delete=models.PROTECT,
        related_name='tickets'
    )
    ticket_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )
    qr_code = models.CharField(
        max_length=255,
        unique=True,
        blank=True,
        help_text="QR code data for venue entry"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    # Venue entry tracking
    is_scanned = models.BooleanField(default=False)
    scanned_at = models.DateTimeField(null=True, blank=True)
    scanned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scanned_tickets',
        limit_choices_to={'role__in': ['ORGANIZER', 'THEATRE_OWNER']}
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = f"TK{uuid.uuid4().hex[:12].upper()}"
        if not self.qr_code:
            self.qr_code = f"{self.ticket_number}_{uuid.uuid4().hex[:8]}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.ticket_number} - {self.seat}"
    
    class Meta:
        verbose_name = 'Ticket'
        verbose_name_plural = 'Tickets'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['qr_code']),
            models.Index(fields=['booking']),
        ]
