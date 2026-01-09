from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden, HttpResponse
from django.db.models import Q, Count, Sum, Avg
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from django.core.paginator import Paginator
from django.urls import reverse
from datetime import timedelta, datetime
import json

from .models import (
    User, Event, Venue, Screen, Show, Seat, SeatCategory,
    Booking, Ticket, Category, Genre, Language
)
from .forms import (
    CustomerRegistrationForm, OrganizerRegistrationForm, TheatreOwnerRegistrationForm,
    CustomLoginForm, CustomPasswordResetForm, CustomSetPasswordForm,
    CustomerProfileForm, OrganizerProfileForm,
    EventForm, VenueForm, ScreenForm, ShowForm, SeatCategoryForm,
    BookingConfirmationForm, EventSearchForm,
    UserApprovalForm, EventApprovalForm, VenueApprovalForm,
    CategoryForm, GenreForm, LanguageForm
)


# ============================================================================
# DECORATORS
# ============================================================================

def role_required(*roles):
    """Decorator to require specific user roles"""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Please login to access this page.')
                return redirect('booking:login')
            if request.user.role not in roles:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('booking:homepage')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def approval_required(view_func):
    """Decorator to require approved status for organizers/theatres"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please login to access this page.')
            return redirect('booking:login')
        if request.user.requires_approval() and not request.user.is_approved():
            messages.warning(request, f'Your account is {request.user.approval_status.lower()}. Please wait for admin approval.')
            return redirect('booking:homepage')
        return view_func(request, *args, **kwargs)
    return wrapper


# ============================================================================
# AUTHENTICATION VIEWS
# ============================================================================

def customer_register(request):
    """Customer registration - auto-approved"""
    if request.user.is_authenticated:
        return redirect('booking:homepage')
    
    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful! Please login.')
            return redirect('booking:login')
    else:
        form = CustomerRegistrationForm()
    
    return render(request, 'booking/auth/customer_register.html', {'form': form})


def organizer_register(request):
    """Event Organizer registration - requires admin approval"""
    if request.user.is_authenticated:
        return redirect('booking:homepage')
    
    if request.method == 'POST':
        form = OrganizerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request,
                'Registration submitted! Your account is pending admin approval. '
                'You will be notified once approved.'
            )
            return redirect('booking:login')
    else:
        form = OrganizerRegistrationForm()
    
    return render(request, 'booking/auth/organizer_register.html', {'form': form})


def theatre_owner_register(request):
    """Theatre Owner registration - requires admin approval"""
    if request.user.is_authenticated:
        return redirect('booking:homepage')
    
    if request.method == 'POST':
        form = TheatreOwnerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request,
                'Registration submitted! Your account is pending admin approval. '
                'You will be notified once approved.'
            )
            return redirect('booking:login')
    else:
        form = TheatreOwnerRegistrationForm()
    
    return render(request, 'booking/auth/theatre_register.html', {'form': form})


def user_login(request):
    """Custom login with role-based redirection"""
    if request.user.is_authenticated:
        return redirect('booking:homepage')
    
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                remember_me = form.cleaned_data.get('remember_me')
                if not remember_me:
                    request.session.set_expiry(0)
                
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                
                # Role-based redirection
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                
                if user.role == 'ADMIN':
                    return redirect('booking:admin_dashboard')
                elif user.role in ['ORGANIZER', 'THEATRE_OWNER']:
                    return redirect('booking:organizer_dashboard')
                else:
                    return redirect('booking:customer_dashboard')
    else:
        form = CustomLoginForm()
    
    return render(request, 'booking/auth/login.html', {'form': form})


@login_required
def user_logout(request):
    """Logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('booking:homepage')


def password_reset_request(request):
    """Password reset request view"""
    if request.method == 'POST':
        form = CustomPasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                request=request,
                use_https=request.is_secure(),
                email_template_name='booking/auth/password_reset_email.html',
            )
            messages.success(request, 'Password reset link has been sent to your email.')
            return redirect('booking:login')
    else:
        form = CustomPasswordResetForm()
    
    return render(request, 'booking/auth/password_reset.html', {'form': form})


# ============================================================================
# PUBLIC VIEWS (GUEST ACCESS)
# ============================================================================

def homepage(request):
    """Homepage with trending and new events"""
    # Get user's selected city from session
    selected_city = request.session.get('selected_city', None)
    
    # Featured/Trending events
    featured_events = Event.objects.filter(
        approval_status='APPROVED',
        is_featured=True
    ).prefetch_related('genres', 'languages')[:8]
    
    # New releases (recent events)
    new_events = Event.objects.filter(
        approval_status='APPROVED'
    ).order_by('-created_at')[:8]
    
    # Filter by city if selected
    if selected_city:
        featured_events = featured_events.filter(
            shows__venue__city=selected_city
        ).distinct()
        new_events = new_events.filter(
            shows__venue__city=selected_city
        ).distinct()
    
    # Categories
    categories = Category.objects.filter(is_active=True)
    
    # Get available cities
    cities = Venue.objects.filter(
        approval_status='APPROVED'
    ).values_list('city', flat=True).distinct().order_by('city')
    
    context = {
        'featured_events': featured_events,
        'new_events': new_events,
        'categories': categories,
        'cities': cities,
        'selected_city': selected_city,
    }
    
    return render(request, 'booking/public/homepage.html', context)


def event_list(request):
    """Browse all approved events with filters"""
    events = Event.objects.filter(approval_status='APPROVED')
    
    # Apply filters
    form = EventSearchForm(request.GET)
    if form.is_valid():
        query = form.cleaned_data.get('query')
        city = form.cleaned_data.get('city')
        category = form.cleaned_data.get('category')
        genre = form.cleaned_data.get('genre')
        language = form.cleaned_data.get('language')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')
        price_min = form.cleaned_data.get('price_min')
        price_max = form.cleaned_data.get('price_max')
        
        if query:
            events = events.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query)
            )
        
        if city:
            events = events.filter(shows__venue__city__icontains=city).distinct()
        
        if category:
            events = events.filter(category=category)
        
        if genre:
            events = events.filter(genres=genre)
        
        if language:
            events = events.filter(languages=language)
        
        if date_from:
            events = events.filter(shows__show_date__gte=date_from).distinct()
        
        if date_to:
            events = events.filter(shows__show_date__lte=date_to).distinct()
        
        if price_min:
            events = events.filter(shows__base_price__gte=price_min).distinct()
        
        if price_max:
            events = events.filter(shows__base_price__lte=price_max).distinct()
    
    # Pagination
    paginator = Paginator(events, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'form': form,
    }
    
    return render(request, 'booking/public/event_list.html', context)


def event_detail(request, slug):
    """Event detail page with shows"""
    event = get_object_or_404(Event, slug=slug, approval_status='APPROVED')
    
    # Get upcoming shows grouped by date
    upcoming_shows = event.shows.filter(
        show_date__gte=timezone.now().date(),
        is_active=True
    ).select_related('venue', 'screen').order_by('show_date', 'show_time')
    
    # Group shows by date
    shows_by_date = {}
    for show in upcoming_shows:
        date_key = show.show_date
        if date_key not in shows_by_date:
            shows_by_date[date_key] = []
        shows_by_date[date_key].append(show)
    
    context = {
        'event': event,
        'shows_by_date': shows_by_date,
    }
    
    return render(request, 'booking/public/event_detail.html', context)


def search_events(request):
    """Advanced search view"""
    return event_list(request)


def select_city(request):
    """Store user's preferred city in session"""
    if request.method == 'POST':
        city = request.POST.get('city')
        if city:
            request.session['selected_city'] = city
            messages.success(request, f'City set to {city}')
    
    return redirect('booking:homepage')


# ============================================================================
# BOOKING FLOW (REGISTERED USERS)
# ============================================================================

@login_required
def show_detail(request, show_id):
    """Show detail with seat availability"""
    show = get_object_or_404(Show, id=show_id, is_active=True)
    
    # Check if booking is still open
    if not show.is_booking_open():
        messages.error(request, 'Booking is closed for this show.')
        return redirect('booking:event_detail', slug=show.event.slug)
    
    # Get seat categories with available seats
    seat_categories = SeatCategory.objects.all().order_by('display_order')
    
    context = {
        'show': show,
        'seat_categories': seat_categories,
    }
    
    return render(request, 'booking/booking/show_detail.html', context)


@login_required
def seat_selection(request, show_id):
    """Interactive seat selection with layout"""
    show = get_object_or_404(Show, id=show_id, is_active=True)
    
    if not show.is_booking_open():
        messages.error(request, 'Booking is closed for this show.')
        return redirect('booking:event_detail', slug=show.event.slug)
    
    # Get all seats for this show
    seats = show.seats.select_related('category').order_by('row', 'seat_number')
    
    # Organize seats by row
    seats_by_row = {}
    for seat in seats:
        if seat.row not in seats_by_row:
            seats_by_row[seat.row] = []
        
        # Check if seat is available
        is_available = seat.is_available and not seat.is_blocked
        is_locked_by_others = seat.is_locked() and seat.locked_by != request.user
        
        seats_by_row[seat.row].append({
            'seat': seat,
            'is_available': is_available and not is_locked_by_others,
            'is_locked_by_me': seat.locked_by == request.user,
        })
    
    # Get seat categories for legend
    seat_categories = SeatCategory.objects.all().order_by('display_order')
    
    context = {
        'show': show,
        'seats_by_row': seats_by_row,
        'seat_categories': seat_categories,
    }
    
    return render(request, 'booking/booking/seat_selection.html', context)


@login_required
def checkout(request, show_id):
    """Checkout page with booking summary"""
    show = get_object_or_404(Show, id=show_id, is_active=True)
    
    # Get seats locked by current user
    locked_seats = show.seats.filter(
        locked_by=request.user,
        locked_until__gt=timezone.now()
    ).select_related('category')
    
    if not locked_seats.exists():
        messages.error(request, 'No seats selected. Please select seats first.')
        return redirect('booking:seat_selection', show_id=show_id)
    
    # Calculate total amount
    total_amount = sum(seat.price for seat in locked_seats)
    
    if request.method == 'POST':
        form = BookingConfirmationForm(request.POST)
        if form.is_valid():
            # Store payment method in session and redirect to payment
            request.session['payment_method'] = form.cleaned_data['payment_method']
            request.session['show_id'] = show_id
            return redirect('booking:process_payment', show_id=show_id)
    else:
        form = BookingConfirmationForm()
    
    context = {
        'show': show,
        'locked_seats': locked_seats,
        'total_amount': total_amount,
        'form': form,
    }
    
    return render(request, 'booking/booking/checkout.html', context)


@login_required
def process_payment(request, show_id):
    """Process payment (simulated)"""
    show = get_object_or_404(Show, id=show_id, is_active=True)
    
    # Get seats locked by current user
    locked_seats = list(show.seats.filter(
        locked_by=request.user,
        locked_until__gt=timezone.now()
    ).select_related('category'))
    
    if not locked_seats:
        messages.error(request, 'Seat lock expired. Please select seats again.')
        return redirect('booking:seat_selection', show_id=show_id)
    
    payment_method = request.session.get('payment_method')
    if not payment_method:
        messages.error(request, 'Invalid payment method.')
        return redirect('booking:checkout', show_id=show_id)
    
    # Calculate total amount
    total_amount = sum(seat.price for seat in locked_seats)
    
    # Create booking
    booking = Booking.objects.create(
        user=request.user,
        show=show,
        total_amount=total_amount,
        booking_status='CONFIRMED',
        payment_method=payment_method,
        payment_status='SUCCESS',
        payment_id=f'PAY{timezone.now().timestamp()}'
    )
    
    # Create tickets and mark seats as unavailable
    for seat in locked_seats:
        Ticket.objects.create(
            booking=booking,
            seat=seat,
            price=seat.price
        )
        seat.is_available = False
        seat.locked_by = None
        seat.locked_until = None
        seat.save()
    
    # Generate QR codes
    booking.generate_qr_codes()
    
    # Clear session
    request.session.pop('payment_method', None)
    request.session.pop('show_id', None)
    
    messages.success(request, 'Booking confirmed successfully!')
    return redirect('booking:booking_confirmation', booking_id=booking.booking_id)


@login_required
def booking_confirmation(request, booking_id):
    """Booking confirmation page with e-ticket"""
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    
    context = {
        'booking': booking,
    }
    
    return render(request, 'booking/booking/confirmation.html', context)


@login_required
def view_ticket(request, booking_id):
    """View ticket details"""
    booking = get_object_or_404(Booking, booking_id=booking_id, user=request.user)
    
    context = {
        'booking': booking,
    }
    
    return render(request, 'booking/booking/ticket.html', context)


# ============================================================================
# API ENDPOINTS
# ============================================================================

@login_required
@require_POST
def api_lock_seats(request):
    """Lock selected seats for current user (AJAX)"""
    try:
        data = json.loads(request.body)
        seat_ids = data.get('seat_ids', [])
        show_id = data.get('show_id')
        
        if not seat_ids or not show_id:
            return JsonResponse({'success': False, 'error': 'Invalid data'})
        
        show = get_object_or_404(Show, id=show_id)
        
        # Unlock any previously locked seats by this user for this show
        show.seats.filter(locked_by=request.user).update(
            locked_by=None,
            locked_until=None
        )
        
        # Lock selected seats
        locked_count = 0
        for seat_id in seat_ids:
            try:
                seat = Seat.objects.get(id=seat_id, show=show)
                if seat.is_available and not seat.is_blocked and not seat.is_locked():
                    seat.lock(request.user, minutes=15)
                    locked_count += 1
            except Seat.DoesNotExist:
                continue
        
        return JsonResponse({
            'success': True,
            'locked_count': locked_count,
            'message': f'{locked_count} seat(s) locked for 15 minutes'
        })
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST
def api_unlock_seats(request):
    """Unlock seats for current user (AJAX)"""
    try:
        data = json.loads(request.body)
        show_id = data.get('show_id')
        
        if not show_id:
            return JsonResponse({'success': False, 'error': 'Invalid data'})
        
        show = get_object_or_404(Show, id=show_id)
        
        # Unlock seats
        unlocked_count = show.seats.filter(locked_by=request.user).update(
            locked_by=None,
            locked_until=None
        )
        
        return JsonResponse({
            'success': True,
            'unlocked_count': unlocked_count
        })
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@require_http_methods(["GET"])
def api_check_seat_availability(request, show_id):
    """Check real-time seat availability (AJAX)"""
    try:
        show = get_object_or_404(Show, id=show_id)
        
        seats = show.seats.select_related('category').order_by('row', 'seat_number')
        
        seat_data = []
        for seat in seats:
            is_locked_by_others = seat.is_locked() and (
                not request.user.is_authenticated or seat.locked_by != request.user
            )
            
            seat_data.append({
                'id': seat.id,
                'row': seat.row,
                'seat_number': seat.seat_number,
                'category': seat.category.name,
                'price': float(seat.price),
                'is_available': seat.is_available and not seat.is_blocked and not is_locked_by_others,
                'is_locked_by_me': request.user.is_authenticated and seat.locked_by == request.user,
            })
        
        return JsonResponse({
            'success': True,
            'seats': seat_data
        })
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@require_http_methods(["GET"])
def api_search_autocomplete(request):
    """Search autocomplete for events and venues (AJAX)"""
    query = request.GET.get('q', '')
    
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    # Search events
    events = Event.objects.filter(
        Q(title__icontains=query),
        approval_status='APPROVED'
    )[:5]
    
    # Search venues
    venues = Venue.objects.filter(
        Q(name__icontains=query),
        approval_status='APPROVED'
    )[:5]
    
    results = []
    
    for event in events:
        results.append({
            'type': 'event',
            'id': event.id,
            'title': event.title,
            'url': reverse('booking:event_detail', kwargs={'slug': event.slug})
        })
    
    for venue in venues:
        results.append({
            'type': 'venue',
            'id': venue.id,
            'title': f'{venue.name} - {venue.city}',
            'url': '#'
        })
    
    return JsonResponse({'results': results})


# ============================================================================
# CUSTOMER DASHBOARD
# ============================================================================

@login_required
@role_required('CUSTOMER')
def customer_dashboard(request):
    """Customer dashboard with bookings overview"""
    # Upcoming bookings
    upcoming_bookings = Booking.objects.filter(
        user=request.user,
        booking_status='CONFIRMED',
        show__show_date__gte=timezone.now().date()
    ).select_related('show', 'show__event', 'show__venue').order_by('show__show_date')[:5]
    
    # Past bookings
    past_bookings = Booking.objects.filter(
        user=request.user,
        booking_status='CONFIRMED',
        show__show_date__lt=timezone.now().date()
    ).select_related('show', 'show__event', 'show__venue').order_by('-show__show_date')[:5]
    
    # Statistics
    total_bookings = Booking.objects.filter(user=request.user, booking_status='CONFIRMED').count()
    total_spent = Booking.objects.filter(
        user=request.user,
        booking_status='CONFIRMED'
    ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    context = {
        'upcoming_bookings': upcoming_bookings,
        'past_bookings': past_bookings,
        'total_bookings': total_bookings,
        'total_spent': total_spent,
    }
    
    return render(request, 'booking/customer/dashboard.html', context)


@login_required
@role_required('CUSTOMER')
def customer_bookings(request):
    """List all customer bookings"""
    bookings = Booking.objects.filter(
        user=request.user
    ).select_related('show', 'show__event', 'show__venue').order_by('-booking_date')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        bookings = bookings.filter(booking_status=status)
    
    # Pagination
    paginator = Paginator(bookings, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'booking/customer/bookings.html', context)


@login_required
@role_required('CUSTOMER')
def customer_profile(request):
    """Customer profile management"""
    if request.method == 'POST':
        form = CustomerProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('booking:customer_profile')
    else:
        form = CustomerProfileForm(instance=request.user)
    
    context = {
        'form': form,
    }
    
    return render(request, 'booking/customer/profile.html', context)


# ============================================================================
# ORGANIZER/THEATRE DASHBOARD
# ============================================================================

@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def organizer_dashboard(request):
    """Organizer/Theatre dashboard with analytics"""
    # Get user's events
    total_events = Event.objects.filter(organizer=request.user).count()
    approved_events = Event.objects.filter(organizer=request.user, approval_status='APPROVED').count()
    pending_events = Event.objects.filter(organizer=request.user, approval_status='PENDING').count()
    
    # Get user's venues
    total_venues = Venue.objects.filter(owner=request.user).count()
    
    # Get bookings for user's shows
    user_shows = Show.objects.filter(event__organizer=request.user)
    total_bookings = Booking.objects.filter(show__in=user_shows, booking_status='CONFIRMED').count()
    total_revenue = Booking.objects.filter(
        show__in=user_shows,
        booking_status='CONFIRMED'
    ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    # Recent bookings
    recent_bookings = Booking.objects.filter(
        show__in=user_shows,
        booking_status='CONFIRMED'
    ).select_related('user', 'show', 'show__event').order_by('-booking_date')[:10]
    
    context = {
        'total_events': total_events,
        'approved_events': approved_events,
        'pending_events': pending_events,
        'total_venues': total_venues,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'recent_bookings': recent_bookings,
    }
    
    return render(request, 'booking/organizer/dashboard.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def organizer_events(request):
    """List all organizer's events"""
    events = Event.objects.filter(
        organizer=request.user
    ).prefetch_related('genres', 'languages').order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        events = events.filter(approval_status=status)
    
    # Pagination
    paginator = Paginator(events, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'booking/organizer/events.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def create_event(request):
    """Create new event"""
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            event = form.save()
            messages.success(request, 'Event created successfully! Waiting for admin approval.')
            return redirect('booking:organizer_events')
    else:
        form = EventForm(user=request.user)
    
    context = {
        'form': form,
        'action': 'Create',
    }
    
    return render(request, 'booking/organizer/event_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def edit_event(request, event_id):
    """Edit existing event"""
    event = get_object_or_404(Event, id=event_id, organizer=request.user)
    
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Event updated successfully!')
            return redirect('booking:organizer_events')
    else:
        form = EventForm(instance=event, user=request.user)
    
    context = {
        'form': form,
        'event': event,
        'action': 'Edit',
    }
    
    return render(request, 'booking/organizer/event_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def delete_event(request, event_id):
    """Delete event"""
    event = get_object_or_404(Event, id=event_id, organizer=request.user)
    
    if request.method == 'POST':
        event.delete()
        messages.success(request, 'Event deleted successfully!')
        return redirect('booking:organizer_events')
    
    context = {
        'event': event,
    }
    
    return render(request, 'booking/organizer/event_confirm_delete.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def organizer_venues(request):
    """List all organizer's venues"""
    venues = Venue.objects.filter(owner=request.user).order_by('-created_at')
    
    context = {
        'venues': venues,
    }
    
    return render(request, 'booking/organizer/venues.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def create_venue(request):
    """Create new venue"""
    if request.method == 'POST':
        form = VenueForm(request.POST, user=request.user)
        if form.is_valid():
            venue = form.save()
            messages.success(request, 'Venue created successfully! Waiting for admin approval.')
            return redirect('booking:organizer_venues')
    else:
        form = VenueForm(user=request.user)
    
    context = {
        'form': form,
        'action': 'Create',
    }
    
    return render(request, 'booking/organizer/venue_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def edit_venue(request, venue_id):
    """Edit existing venue"""
    venue = get_object_or_404(Venue, id=venue_id, owner=request.user)
    
    if request.method == 'POST':
        form = VenueForm(request.POST, instance=venue, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Venue updated successfully!')
            return redirect('booking:organizer_venues')
    else:
        form = VenueForm(instance=venue, user=request.user)
    
    context = {
        'form': form,
        'venue': venue,
        'action': 'Edit',
    }
    
    return render(request, 'booking/organizer/venue_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def venue_screens(request, venue_id):
    """Manage screens for a venue"""
    venue = get_object_or_404(Venue, id=venue_id, owner=request.user)
    screens = venue.screens.all()
    
    if request.method == 'POST':
        form = ScreenForm(request.POST)
        if form.is_valid():
            screen = form.save(commit=False)
            screen.venue = venue
            screen.save()
            messages.success(request, 'Screen added successfully!')
            return redirect('booking:venue_screens', venue_id=venue_id)
    else:
        form = ScreenForm()
    
    context = {
        'venue': venue,
        'screens': screens,
        'form': form,
    }
    
    return render(request, 'booking/organizer/venue_screens.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def organizer_shows(request):
    """List all organizer's shows"""
    shows = Show.objects.filter(
        event__organizer=request.user
    ).select_related('event', 'venue', 'screen').order_by('-show_date', '-show_time')
    
    # Pagination
    paginator = Paginator(shows, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'booking/organizer/shows.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def create_show(request):
    """Schedule new show"""
    if request.method == 'POST':
        form = ShowForm(request.POST, user=request.user)
        if form.is_valid():
            show = form.save()
            
            # Auto-create seats based on screen layout
            if show.screen:
                screen = show.screen
                # Get default seat category
                default_category = SeatCategory.objects.first()
                
                if default_category:
                    # Create seats
                    for row_num in range(1, screen.total_rows + 1):
                        row_letter = chr(64 + row_num)  # A, B, C, etc.
                        for seat_num in range(1, screen.seats_per_row + 1):
                            Seat.objects.create(
                                show=show,
                                row=row_letter,
                                seat_number=seat_num,
                                category=default_category,
                                price=show.base_price,
                                is_available=True
                            )
            
            messages.success(request, 'Show created successfully!')
            return redirect('booking:organizer_shows')
    else:
        form = ShowForm(user=request.user)
    
    context = {
        'form': form,
        'action': 'Create',
    }
    
    return render(request, 'booking/organizer/show_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def edit_show(request, show_id):
    """Edit existing show"""
    show = get_object_or_404(Show, id=show_id, event__organizer=request.user)
    
    if request.method == 'POST':
        form = ShowForm(request.POST, instance=show, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Show updated successfully!')
            return redirect('booking:organizer_shows')
    else:
        form = ShowForm(instance=show, user=request.user)
    
    context = {
        'form': form,
        'show': show,
        'action': 'Edit',
    }
    
    return render(request, 'booking/organizer/show_form.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def show_bookings(request, show_id):
    """View bookings for a specific show"""
    show = get_object_or_404(Show, id=show_id, event__organizer=request.user)
    
    bookings = Booking.objects.filter(
        show=show,
        booking_status='CONFIRMED'
    ).select_related('user').prefetch_related('tickets').order_by('-booking_date')
    
    # Statistics
    total_bookings = bookings.count()
    total_revenue = bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_seats_booked = show.seats.filter(is_available=False).count()
    available_seats = show.available_seats_count()
    
    context = {
        'show': show,
        'bookings': bookings,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'total_seats_booked': total_seats_booked,
        'available_seats': available_seats,
    }
    
    return render(request, 'booking/organizer/show_bookings.html', context)


@login_required
@role_required('ORGANIZER', 'THEATRE_OWNER')
@approval_required
def organizer_analytics(request):
    """Analytics and reports for organizer"""
    # Event-wise performance
    events = Event.objects.filter(organizer=request.user, approval_status='APPROVED')
    
    event_stats = []
    for event in events:
        shows = Show.objects.filter(event=event)
        bookings = Booking.objects.filter(show__in=shows, booking_status='CONFIRMED')
        
        event_stats.append({
            'event': event,
            'total_shows': shows.count(),
            'total_bookings': bookings.count(),
            'total_revenue': bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        })
    
    context = {
        'event_stats': event_stats,
    }
    
    return render(request, 'booking/organizer/analytics.html', context)


# ============================================================================
# ADMIN DASHBOARD
# ============================================================================

@login_required
@role_required('ADMIN')
def admin_dashboard(request):
    """Admin dashboard with platform overview"""
    # User statistics
    total_users = User.objects.count()
    total_customers = User.objects.filter(role='CUSTOMER').count()
    total_organizers = User.objects.filter(role='ORGANIZER').count()
    total_theatres = User.objects.filter(role='THEATRE_OWNER').count()
    
    # Pending approvals
    pending_organizers = User.objects.filter(
        role__in=['ORGANIZER', 'THEATRE_OWNER'],
        approval_status='PENDING'
    ).count()
    pending_events = Event.objects.filter(approval_status='PENDING').count()
    pending_venues = Venue.objects.filter(approval_status='PENDING').count()
    
    # Event statistics
    total_events = Event.objects.filter(approval_status='APPROVED').count()
    total_venues = Venue.objects.filter(approval_status='APPROVED').count()
    
    # Booking statistics
    total_bookings = Booking.objects.filter(booking_status='CONFIRMED').count()
    total_revenue = Booking.objects.filter(
        booking_status='CONFIRMED'
    ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    # Recent activity
    recent_bookings = Booking.objects.filter(
        booking_status='CONFIRMED'
    ).select_related('user', 'show', 'show__event').order_by('-booking_date')[:10]
    
    context = {
        'total_users': total_users,
        'total_customers': total_customers,
        'total_organizers': total_organizers,
        'total_theatres': total_theatres,
        'pending_organizers': pending_organizers,
        'pending_events': pending_events,
        'pending_venues': pending_venues,
        'total_events': total_events,
        'total_venues': total_venues,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'recent_bookings': recent_bookings,
    }
    
    return render(request, 'booking/admin/dashboard.html', context)


@login_required
@role_required('ADMIN')
def admin_users(request):
    """List all users"""
    users = User.objects.all().order_by('-created_at')
    
    # Filter by role
    role = request.GET.get('role')
    if role:
        users = users.filter(role=role)
    
    # Pagination
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'booking/admin/users.html', context)


@login_required
@role_required('ADMIN')
def admin_user_detail(request, user_id):
    """View user details"""
    user = get_object_or_404(User, id=user_id)
    
    # Get user's bookings if customer
    bookings = None
    if user.role == 'CUSTOMER':
        bookings = Booking.objects.filter(user=user).order_by('-booking_date')[:10]
    
    # Get user's events if organizer
    events = None
    venues = None
    if user.role in ['ORGANIZER', 'THEATRE_OWNER']:
        events = Event.objects.filter(organizer=user).order_by('-created_at')[:10]
        venues = Venue.objects.filter(owner=user).order_by('-created_at')[:10]
    
    context = {
        'user_obj': user,
        'bookings': bookings,
        'events': events,
        'venues': venues,
    }
    
    return render(request, 'booking/admin/user_detail.html', context)


@login_required
@role_required('ADMIN')
def admin_block_user(request, user_id):
    """Block/unblock user"""
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        if user.approval_status == 'SUSPENDED':
            user.approval_status = 'APPROVED'
            messages.success(request, f'User {user.username} unblocked successfully!')
        else:
            user.approval_status = 'SUSPENDED'
            messages.success(request, f'User {user.username} blocked successfully!')
        user.save()
        return redirect('booking:admin_user_detail', user_id=user_id)
    
    context = {
        'user_obj': user,
    }
    
    return render(request, 'booking/admin/user_block_confirm.html', context)


@login_required
@role_required('ADMIN')
def admin_pending_organizers(request):
    """List pending organizer/theatre applications"""
    pending_users = User.objects.filter(
        role__in=['ORGANIZER', 'THEATRE_OWNER'],
        approval_status='PENDING'
    ).order_by('-created_at')
    
    context = {
        'pending_users': pending_users,
    }
    
    return render(request, 'booking/admin/pending_organizers.html', context)


@login_required
@role_required('ADMIN')
def admin_approve_organizer(request, user_id):
    """Approve/reject organizer or theatre owner"""
    user = get_object_or_404(User, id=user_id, role__in=['ORGANIZER', 'THEATRE_OWNER'])
    
    if request.method == 'POST':
        form = UserApprovalForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            status = form.cleaned_data['approval_status']
            messages.success(request, f'User {user.username} {status.lower()} successfully!')
            return redirect('booking:admin_pending_organizers')
    else:
        form = UserApprovalForm(instance=user)
    
    context = {
        'user_obj': user,
        'form': form,
    }
    
    return render(request, 'booking/admin/approve_organizer.html', context)


@login_required
@role_required('ADMIN')
def admin_pending_events(request):
    """List pending events"""
    pending_events = Event.objects.filter(
        approval_status='PENDING'
    ).select_related('organizer', 'category').order_by('-created_at')
    
    context = {
        'pending_events': pending_events,
    }
    
    return render(request, 'booking/admin/pending_events.html', context)


@login_required
@role_required('ADMIN')
def admin_approve_event(request, event_id):
    """Approve/reject event"""
    event = get_object_or_404(Event, id=event_id)
    
    if request.method == 'POST':
        form = EventApprovalForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            status = form.cleaned_data['approval_status']
            messages.success(request, f'Event "{event.title}" {status.lower()} successfully!')
            return redirect('booking:admin_pending_events')
    else:
        form = EventApprovalForm(instance=event)
    
    context = {
        'event': event,
        'form': form,
    }
    
    return render(request, 'booking/admin/approve_event.html', context)


@login_required
@role_required('ADMIN')
def admin_pending_venues(request):
    """List pending venues"""
    pending_venues = Venue.objects.filter(
        approval_status='PENDING'
    ).select_related('owner').order_by('-created_at')
    
    context = {
        'pending_venues': pending_venues,
    }
    
    return render(request, 'booking/admin/pending_venues.html', context)


@login_required
@role_required('ADMIN')
def admin_approve_venue(request, venue_id):
    """Approve/reject venue"""
    venue = get_object_or_404(Venue, id=venue_id)
    
    if request.method == 'POST':
        form = VenueApprovalForm(request.POST, instance=venue)
        if form.is_valid():
            form.save()
            status = form.cleaned_data['approval_status']
            messages.success(request, f'Venue "{venue.name}" {status.lower()} successfully!')
            return redirect('booking:admin_pending_venues')
    else:
        form = VenueApprovalForm(instance=venue)
    
    context = {
        'venue': venue,
        'form': form,
    }
    
    return render(request, 'booking/admin/approve_venue.html', context)


@login_required
@role_required('ADMIN')
def admin_categories(request):
    """Manage categories"""
    categories = Category.objects.all().order_by('name')
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('booking:admin_categories')
    else:
        form = CategoryForm()
    
    context = {
        'categories': categories,
        'form': form,
    }
    
    return render(request, 'booking/admin/categories.html', context)


@login_required
@role_required('ADMIN')
def admin_genres(request):
    """Manage genres"""
    genres = Genre.objects.all().select_related('category').order_by('category', 'name')
    
    if request.method == 'POST':
        form = GenreForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Genre created successfully!')
            return redirect('booking:admin_genres')
    else:
        form = GenreForm()
    
    context = {
        'genres': genres,
        'form': form,
    }
    
    return render(request, 'booking/admin/genres.html', context)


@login_required
@role_required('ADMIN')
def admin_languages(request):
    """Manage languages"""
    languages = Language.objects.all().order_by('name')
    
    if request.method == 'POST':
        form = LanguageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Language added successfully!')
            return redirect('booking:admin_languages')
    else:
        form = LanguageForm()
    
    context = {
        'languages': languages,
        'form': form,
    }
    
    return render(request, 'booking/admin/languages.html', context)


@login_required
@role_required('ADMIN')
def admin_reports(request):
    """Platform analytics and reports"""
    # Booking trends (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_bookings = Booking.objects.filter(
        booking_date__gte=thirty_days_ago,
        booking_status='CONFIRMED'
    )
    
    # Revenue by category
    category_revenue = []
    for category in Category.objects.filter(is_active=True):
        revenue = Booking.objects.filter(
            show__event__category=category,
            booking_status='CONFIRMED'
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        
        category_revenue.append({
            'category': category.name,
            'revenue': revenue
        })
    
    # Top events by bookings
    top_events = Event.objects.filter(
        approval_status='APPROVED'
    ).annotate(
        booking_count=Count('shows__bookings', filter=Q(shows__bookings__booking_status='CONFIRMED'))
    ).order_by('-booking_count')[:10]
    
    context = {
        'recent_bookings_count': recent_bookings.count(),
        'recent_revenue': recent_bookings.aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        'category_revenue': category_revenue,
        'top_events': top_events,
    }
    
    return render(request, 'booking/admin/reports.html', context)
