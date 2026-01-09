# ShowSphere - Event & Movie Ticket Booking Platform

## Overview
ShowSphere is a comprehensive Django-based backend for an online event and movie ticket booking platform. The system supports multiple user roles with sophisticated approval workflows and booking management.

## Features

### User Management
- **Custom User Model** with role-based access control
- **Four User Roles**:
  - Customer (auto-approved)
  - Event Organizer (requires admin approval)
  - Theatre Owner (requires admin approval)
  - Admin
- Email verification system
- Approval workflow for organizers and theatre owners
- Forgot password functionality

### Event & Venue Management
- Category-based organization (Movies, Concerts, Sports, Comedy, Shows)
- Genre and language support
- Venue and screen management
- Seat layout configuration
- Multiple seat categories (Silver, Gold, Premium, VIP)
- Show scheduling with date and time management

### Booking System
- Interactive seat selection
- Real-time seat locking (15-minute hold during booking)
- Multiple payment methods (UPI, Card, Wallet)
- Unique booking ID generation
- E-ticket with QR code generation
- Booking history tracking

### QR Code Scanning
- Entry verification at venues
- Scan tracking (who scanned, when scanned)
- Support for organizer/theatre owner scanning

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. **Clone or navigate to the project directory**
```bash
cd ShowSphere
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Run migrations**
```bash
python manage.py makemigrations
python manage.py migrate
```

4. **Create a superuser (Admin)**
```bash
python manage.py createsuperuser
```

5. **Run the development server**
```bash
python manage.py runserver
```

6. **Access the admin panel**
```
http://127.0.0.1:8000/admin/
```

## Database Models

### User Management
- **User** - Custom user model with role-based authentication and approval workflow

### Content Management
- **Category** - Event categories (Movies, Concerts, Sports, etc.)
- **Genre** - Genres within categories
- **Language** - Supported languages

### Venue Management
- **Venue** - Physical locations for events
- **Screen** - Screens/halls within venues
- **SeatCategory** - Seat types with pricing

### Event Management
- **Event** - Movies and events
- **Show** - Specific screenings/showings

### Booking System
- **Seat** - Individual seats with availability tracking
- **Booking** - Customer bookings with payment tracking
- **Ticket** - Individual tickets with QR codes

## Model Relationships

```
User (organizer) --< Event --< Show >-- Venue >-- Screen
                                |               |
                                v               v
                            Booking --< Ticket >-- Seat
                                |
                                v
                            User (customer)
```

## Key Features Implementation

### Role-Based Access Control
```python
# User roles
CUSTOMER = 'CUSTOMER'
ORGANIZER = 'ORGANIZER'
THEATRE_OWNER = 'THEATRE_OWNER'
ADMIN = 'ADMIN'

# Auto-approval for customers
# Manual approval required for organizers/theatre owners
```

### Approval Workflow
1. Organizer/Theatre Owner registers
2. Account status: PENDING
3. Admin receives notification
4. Admin approves/rejects
5. User receives email notification
6. Approved users can create events/venues

### Seat Locking Mechanism
```python
# Lock seat for 15 minutes during booking
seat.lock(user, minutes=15)

# Check if seat is locked
if seat.is_locked():
    # Seat unavailable for other users
    pass

# Release seat after successful booking or timeout
seat.unlock()
```

### QR Code Generation
```python
# Auto-generated unique QR code for each ticket
ticket_number = "TK" + uuid.uuid4().hex[:12].upper()
qr_code = f"{ticket_number}_{uuid.uuid4().hex[:8]}"
```

## Admin Panel Features

All models are registered in the Django admin with:
- List displays for easy browsing
- Filters for quick access
- Search functionality
- Raw ID fields for performance
- Readonly fields for audit trails

## API Development Recommendations

When building the API (future step), consider:

1. **Django REST Framework** - For RESTful API development
2. **JWT Authentication** - For secure token-based auth
3. **Email Backend** - For verification and notifications
4. **Payment Gateway Integration** - For actual payment processing
5. **Celery** - For async tasks (email sending, seat unlocking)
6. **Redis** - For caching and seat locking
7. **QR Code Library** - For generating actual QR code images

## Security Considerations

- Custom user model configured with proper authentication
- Password validation enabled
- CSRF protection enabled
- Admin approval required for business accounts
- Seat locking prevents double booking
- QR codes are unique and trackable

## Database Optimizations

The models include:
- Database indexes on frequently queried fields
- Unique constraints to prevent duplicates
- Foreign key relationships with appropriate `on_delete` behaviors
- `select_related` and `prefetch_related` opportunities

## Future Enhancements

- REST API endpoints
- Email notification system
- Payment gateway integration
- Advanced analytics dashboard
- Mobile app support
- Multi-language support
- Social media integration
- Reviews and ratings
- Seat map visualization
- Dynamic pricing
- Discount codes and offers

## File Structure

```
ShowSphere/
├── booking/                 # Main app
│   ├── migrations/         # Database migrations
│   ├── __init__.py
│   ├── admin.py           # Admin configuration
│   ├── apps.py
│   ├── models.py          # All database models
│   ├── tests.py
│   └── views.py
├── showsphere/            # Project settings
│   ├── __init__.py
│   ├── settings.py        # Django settings
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Configuration

### Media Files
```python
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### Custom User Model
```python
AUTH_USER_MODEL = 'booking.User'
```

### Timezone
```python
TIME_ZONE = 'Asia/Kolkata'
```

## Contributing

When adding new features:
1. Create feature branch
2. Update models if needed
3. Create migrations
4. Test thoroughly
5. Update documentation

## License

[Your License Here]

## Contact

[Your Contact Information]

---

**Note**: This is the backend implementation only. Frontend development and API endpoints are planned for future phases.
