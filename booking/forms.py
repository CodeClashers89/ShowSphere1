from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from django.core.exceptions import ValidationError
from .models import (
    User, Event, Venue, Screen, Show, Seat, 
    SeatCategory, Booking, Category, Genre, Language
)


# ============================================================================
# AUTHENTICATION FORMS
# ============================================================================

class CustomerRegistrationForm(UserCreationForm):
    """
    Registration form for regular customers
    Auto-approved upon email verification
    """
    name = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name'
        })
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address'
        })
    )
    phone = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Phone Number'
        })
    )
    address = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Complete Address',
            'rows': 3
        })
    )
    
    class Meta:
        model = User
        fields = ['email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
        self.fields['password1'].label = 'Password'
        self.fields['password2'].label = 'Confirm Password'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'CUSTOMER'
        user.approval_status = 'APPROVED'  # Auto-approved
        user.email = self.cleaned_data['email']
        user.username = self.cleaned_data['email']  # Use email as username
        user.phone = self.cleaned_data['phone']
        user.venue_address = self.cleaned_data['address']
        
        # Split name into first_name and last_name
        name_parts = self.cleaned_data['name'].strip().split(' ', 1)
        user.first_name = name_parts[0]
        user.last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        if commit:
            user.save()
        return user


class OrganizerRegistrationForm(UserCreationForm):
    """
    Registration form for Event Organizers
    Requires admin approval
    """
    name = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name'
        })
    )
    company_name = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Company Name'
        })
    )
    company_email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Company Email'
        })
    )
    contact_number_1 = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contact Number 1'
        })
    )
    contact_number_2 = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contact Number 2'
        })
    )
    location = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Where Based (Location/City)'
        })
    )
    avg_event_pricing = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=True,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Average Pricing of Events',
            'step': '0.01',
            'min': '0'
        })
    )
    
    class Meta:
        model = User
        fields = ['company_email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
        self.fields['password1'].label = 'Password'
        self.fields['password2'].label = 'Confirm Password'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'ORGANIZER'
        user.approval_status = 'PENDING'  # Requires admin approval
        user.email = self.cleaned_data['company_email']
        user.username = self.cleaned_data['company_email']  # Use email as username
        user.organization_name = self.cleaned_data['company_name']
        user.city = self.cleaned_data['location']
        user.phone = self.cleaned_data['contact_number_1']
        
        # Store second contact number in venue_address field temporarily
        # (You may want to add a new field to the User model for this)
        user.venue_address = f"Contact 2: {self.cleaned_data['contact_number_2']}\nAvg Pricing: {self.cleaned_data['avg_event_pricing']}"
        
        # Split name into first_name and last_name
        name_parts = self.cleaned_data['name'].strip().split(' ', 1)
        user.first_name = name_parts[0]
        user.last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        if commit:
            user.save()
        return user


class TheatreOwnerRegistrationForm(UserCreationForm):
    """
    Registration form for Theatre Owners
    Requires admin approval
    """
    name = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name'
        })
    )
    theatre_name = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Theatre Name'
        })
    )
    theatre_email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Theatre Email'
        })
    )
    theatre_location = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Theatre Location (City/Area)'
        })
    )
    contact_number_1 = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contact Number 1'
        })
    )
    contact_number_2 = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contact Number 2'
        })
    )
    
    class Meta:
        model = User
        fields = ['theatre_email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })
        self.fields['password1'].label = 'Password'
        self.fields['password2'].label = 'Confirm Password'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'THEATRE_OWNER'
        user.approval_status = 'PENDING'  # Requires admin approval
        user.email = self.cleaned_data['theatre_email']
        user.username = self.cleaned_data['theatre_email']  # Use email as username
        user.organization_name = self.cleaned_data['theatre_name']
        user.city = self.cleaned_data['theatre_location']
        user.phone = self.cleaned_data['contact_number_1']
        
        # Store second contact number in venue_address field temporarily
        user.venue_address = f"Contact 2: {self.cleaned_data['contact_number_2']}"
        
        # Split name into first_name and last_name
        name_parts = self.cleaned_data['name'].strip().split(' ', 1)
        user.first_name = name_parts[0]
        user.last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        if commit:
            user.save()
        return user


class CustomLoginForm(AuthenticationForm):
    """
    Custom login form with role-based redirection support
    """
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or Email',
            'autofocus': True
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        
        # Check if user exists and their approval status
        if username:
            try:
                user = User.objects.get(username=username)
                if user.requires_approval() and user.approval_status != 'APPROVED':
                    raise ValidationError(
                        f"Your account is {user.approval_status.lower()}. "
                        "Please wait for admin approval."
                    )
            except User.DoesNotExist:
                pass  # Let the default authentication handle this
        
        return cleaned_data


class CustomPasswordResetForm(PasswordResetForm):
    """
    Custom password reset form for all user types
    """
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your registered email',
            'autocomplete': 'email'
        })
    )


class CustomSetPasswordForm(SetPasswordForm):
    """
    Custom set password form with validation
    """
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'New Password',
            'autocomplete': 'new-password'
        }),
        strip=False,
    )
    new_password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm New Password',
            'autocomplete': 'new-password'
        }),
        strip=False,
    )


# ============================================================================
# USER PROFILE FORMS
# ============================================================================

class CustomerProfileForm(forms.ModelForm):
    """
    Profile update form for customers
    """
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'city', 'phone']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
        }


class OrganizerProfileForm(forms.ModelForm):
    """
    Profile update form for organizers and theatre owners
    """
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'organization_name',
            'city', 'venue_address', 'phone'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'organization_name': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'venue_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
        }


# ============================================================================
# EVENT & MOVIE MANAGEMENT FORMS
# ============================================================================

class EventForm(forms.ModelForm):
    """
    Form for creating/editing events and movies
    Used by organizers and theatre owners
    """
    class Meta:
        model = Event
        fields = [
            'title', 'description', 'category', 'genres', 'languages',
            'duration_minutes', 'poster', 'trailer_url', 'age_rating', 'is_featured'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Event/Movie Title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Detailed description',
                'rows': 5
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'genres': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'languages': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'duration_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Duration in minutes'
            }),
            'poster': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'trailer_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'YouTube URL (optional)'
            }),
            'age_rating': forms.Select(attrs={'class': 'form-select'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Make is_featured only available for admins
        if self.user and self.user.role != 'ADMIN':
            self.fields['is_featured'].widget = forms.HiddenInput()
            self.fields['is_featured'].initial = False
    
    def save(self, commit=True):
        event = super().save(commit=False)
        if self.user:
            event.organizer = self.user
        if commit:
            event.save()
            self.save_m2m()  # Save many-to-many relationships
        return event


# ============================================================================
# VENUE MANAGEMENT FORMS
# ============================================================================

class VenueForm(forms.ModelForm):
    """
    Form for creating/editing venues
    """
    class Meta:
        model = Venue
        fields = [
            'name', 'address', 'city', 'state', 'pincode',
            'latitude', 'longitude', 'facilities'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Venue/Theatre Name'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Complete Address',
                'rows': 3
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City'
            }),
            'state': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'State'
            }),
            'pincode': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'PIN Code'
            }),
            'latitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Latitude (optional)',
                'step': '0.000001'
            }),
            'longitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Longitude (optional)',
                'step': '0.000001'
            }),
            'facilities': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Facilities (e.g., Parking, Food Court, etc.)',
                'rows': 3
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        venue = super().save(commit=False)
        if self.user:
            venue.owner = self.user
        if commit:
            venue.save()
        return venue


class ScreenForm(forms.ModelForm):
    """
    Form for adding screens/halls to a venue
    """
    class Meta:
        model = Screen
        fields = [
            'name', 'total_seats', 'total_rows', 'seats_per_row',
            'screen_type', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Screen/Hall Name (e.g., Screen 1, Hall A)'
            }),
            'total_seats': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Total number of seats'
            }),
            'total_rows': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Number of rows'
            }),
            'seats_per_row': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Seats per row'
            }),
            'screen_type': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        total_seats = cleaned_data.get('total_seats')
        total_rows = cleaned_data.get('total_rows')
        seats_per_row = cleaned_data.get('seats_per_row')
        
        if total_seats and total_rows and seats_per_row:
            if total_seats != (total_rows * seats_per_row):
                raise ValidationError(
                    'Total seats must equal total rows × seats per row'
                )
        
        return cleaned_data


# ============================================================================
# SHOW MANAGEMENT FORMS
# ============================================================================

class ShowForm(forms.ModelForm):
    """
    Form for scheduling shows/screenings
    """
    class Meta:
        model = Show
        fields = [
            'event', 'venue', 'screen', 'show_date', 'show_time',
            'end_time', 'base_price', 'is_active'
        ]
        widgets = {
            'event': forms.Select(attrs={'class': 'form-select'}),
            'venue': forms.Select(attrs={'class': 'form-select'}),
            'screen': forms.Select(attrs={'class': 'form-select'}),
            'show_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'show_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'end_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'base_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Base ticket price',
                'step': '0.01'
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filter events and venues based on user
        if self.user and self.user.role in ['ORGANIZER', 'THEATRE_OWNER']:
            self.fields['event'].queryset = Event.objects.filter(
                organizer=self.user,
                approval_status='APPROVED'
            )
            self.fields['venue'].queryset = Venue.objects.filter(
                owner=self.user,
                approval_status='APPROVED'
            )
    
    def clean(self):
        cleaned_data = super().clean()
        show_date = cleaned_data.get('show_date')
        show_time = cleaned_data.get('show_time')
        
        # Ensure show is in the future
        if show_date and show_time:
            from django.utils import timezone
            import datetime
            show_datetime = timezone.make_aware(
                datetime.datetime.combine(show_date, show_time)
            )
            if show_datetime <= timezone.now():
                raise ValidationError('Show must be scheduled in the future')
        
        return cleaned_data


class SeatCategoryForm(forms.ModelForm):
    """
    Form for creating seat categories (Silver, Gold, Premium, etc.)
    """
    class Meta:
        model = SeatCategory
        fields = ['name', 'color_code', 'description', 'display_order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Category Name (e.g., Silver, Gold)'
            }),
            'color_code': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color',
                'placeholder': '#FF5733'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Category description'
            }),
            'display_order': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Display order (lower appears first)'
            }),
        }


# ============================================================================
# BOOKING FORMS
# ============================================================================

class SeatSelectionForm(forms.Form):
    """
    Form for selecting seats during booking
    """
    selected_seats = forms.MultipleChoiceField(
        required=True,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'seat-checkbox'
        })
    )
    
    def __init__(self, *args, **kwargs):
        show = kwargs.pop('show', None)
        super().__init__(*args, **kwargs)
        
        if show:
            # Get available seats for this show
            available_seats = Seat.objects.filter(
                show=show,
                is_available=True,
                is_blocked=False
            ).select_related('category')
            
            # Create choices
            choices = [
                (seat.id, f"{seat.row}{seat.seat_number} - {seat.category.name} - ₹{seat.price}")
                for seat in available_seats
            ]
            self.fields['selected_seats'].choices = choices


class BookingConfirmationForm(forms.ModelForm):
    """
    Form for confirming booking with payment method
    """
    class Meta:
        model = Booking
        fields = ['payment_method']
        widgets = {
            'payment_method': forms.RadioSelect(attrs={
                'class': 'form-check-input'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['payment_method'].required = True


# ============================================================================
# SEARCH & FILTER FORMS
# ============================================================================

class EventSearchForm(forms.Form):
    """
    Advanced search and filter form for events/movies
    """
    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search events, movies, venues...'
        })
    )
    city = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'City'
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    genre = forms.ModelChoiceField(
        queryset=Genre.objects.all(),
        required=False,
        empty_label="All Genres",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    language = forms.ModelChoiceField(
        queryset=Language.objects.all(),
        required=False,
        empty_label="All Languages",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    price_min = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min Price',
            'step': '0.01'
        })
    )
    price_max = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max Price',
            'step': '0.01'
        })
    )


# ============================================================================
# ADMIN FORMS
# ============================================================================

class UserApprovalForm(forms.ModelForm):
    """
    Form for admin to approve/reject organizers and theatre owners
    """
    admin_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Admin notes (optional)'
        })
    )
    
    class Meta:
        model = User
        fields = ['approval_status']
        widgets = {
            'approval_status': forms.Select(attrs={'class': 'form-select'})
        }


class EventApprovalForm(forms.ModelForm):
    """
    Form for admin to approve/reject events
    """
    admin_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Rejection reason or notes (optional)'
        })
    )
    
    class Meta:
        model = Event
        fields = ['approval_status', 'is_featured']
        widgets = {
            'approval_status': forms.Select(attrs={'class': 'form-select'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class VenueApprovalForm(forms.ModelForm):
    """
    Form for admin to approve/reject venues
    """
    admin_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Rejection reason or notes (optional)'
        })
    )
    
    class Meta:
        model = Venue
        fields = ['approval_status', 'is_active']
        widgets = {
            'approval_status': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


# ============================================================================
# CATEGORY & GENRE MANAGEMENT FORMS (ADMIN)
# ============================================================================

class CategoryForm(forms.ModelForm):
    """
    Form for creating/editing categories
    """
    class Meta:
        model = Category
        fields = ['name', 'icon', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Category Name'
            }),
            'icon': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class GenreForm(forms.ModelForm):
    """
    Form for creating/editing genres
    """
    class Meta:
        model = Genre
        fields = ['name', 'category', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Genre Name'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }


class LanguageForm(forms.ModelForm):
    """
    Form for adding supported languages
    """
    class Meta:
        model = Language
        fields = ['name', 'code']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Language Name (e.g., English)'
            }),
            'code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Language Code (e.g., en)'
            }),
        }
