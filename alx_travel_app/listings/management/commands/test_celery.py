#!/usr/bin/env python3
"""
Management command to test Celery background tasks.

This command helps verify that the Celery configuration is working correctly
and that email tasks are being processed asynchronously.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from listings.models import Listing, Booking
from listings.tasks import send_booking_confirmation_email
from datetime import date, timedelta


class Command(BaseCommand):
    help = 'Test Celery background tasks for email notifications'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--booking-id',
            type=int,
            help='Specific booking ID to test email for',
        )
        parser.add_argument(
            '--create-test-booking',
            action='store_true',
            help='Create a test booking and send email',
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        
        if options['create_test_booking']:
            self.create_test_booking_and_send_email()
        elif options['booking_id']:
            self.test_existing_booking_email(options['booking_id'])
        else:
            self.show_usage()
    
    def create_test_booking_and_send_email(self):
        """Create a test booking and trigger email task."""
        try:
            # Get or create a test user
            user, created = User.objects.get_or_create(
                username='test_user',
                defaults={
                    'email': 'test@example.com',
                    'first_name': 'Test',
                    'last_name': 'User',
                }
            )
            
            if created:
                self.stdout.write(f"Created test user: {user.username}")
            
            # Get or create a test listing
            host, _ = User.objects.get_or_create(
                username='test_host',
                defaults={
                    'email': 'host@example.com',
                    'first_name': 'Test',
                    'last_name': 'Host',
                }
            )
            
            listing, created = Listing.objects.get_or_create(
                title='Test Apartment for Celery',
                defaults={
                    'description': 'A test listing for Celery email testing',
                    'price_per_night': 100.00,
                    'address': '123 Test Street, Test City',
                    'host': host,
                }
            )
            
            if created:
                self.stdout.write(f"Created test listing: {listing.title}")
            
            # Create a test booking
            check_in = date.today() + timedelta(days=7)
            check_out = check_in + timedelta(days=3)
            
            booking = Booking.objects.create(
                listing=listing,
                user=user,
                check_in=check_in,
                check_out=check_out,
                guests=2,
            )
            
            self.stdout.write(f"Created test booking: {booking.id}")
            
            # Trigger the email task
            self.stdout.write("Triggering booking confirmation email task...")
            task = send_booking_confirmation_email.delay(booking.id)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Email task queued successfully!"
                    f"\nTask ID: {task.id}"
                    f"\nBooking ID: {booking.id}"
                    f"\nCustomer Email: {user.email}"
                    f"\nCheck Celery worker logs to verify email processing."
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Error creating test booking: {str(e)}")
            )
    
    def test_existing_booking_email(self, booking_id):
        """Test email task for an existing booking."""
        try:
            booking = Booking.objects.get(id=booking_id)
            
            self.stdout.write(f"Found booking: {booking}")
            self.stdout.write(f"Customer: {booking.user.email}")
            
            # Trigger the email task
            self.stdout.write("Triggering booking confirmation email task...")
            task = send_booking_confirmation_email.delay(booking_id)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Email task queued successfully!"
                    f"\nTask ID: {task.id}"
                    f"\nBooking ID: {booking_id}"
                    f"\nCustomer Email: {booking.user.email}"
                    f"\nCheck Celery worker logs to verify email processing."
                )
            )
            
        except Booking.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"❌ Booking with ID {booking_id} not found.")
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Error testing booking email: {str(e)}")
            )
    
    def show_usage(self):
        """Show usage instructions."""
        self.stdout.write(
            self.style.WARNING(
                "📋 Celery Email Test Command\n"
                "\nUsage options:\n"
                "1. Test with existing booking:\n"
                "   python manage.py test_celery --booking-id=1\n"
                "\n2. Create test booking and send email:\n"
                "   python manage.py test_celery --create-test-booking\n"
                "\n🔧 Prerequisites:\n"
                "- RabbitMQ server running\n"
                "- Celery worker running: celery -A alx_travel_app worker --loglevel=info\n"
                "- Email configuration in .env file\n"
                "\n📧 Email will be sent to the booking's user email address."
            )
        )
