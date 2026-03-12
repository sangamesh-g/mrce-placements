"""
Custom command to create a superuser with complete board member profile
Usage: python manage.py createboardsuperuser
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.core.exceptions import ValidationError
from accounts.models import User, BoardMemberProfile


class Command(BaseCommand):
    help = 'Create a superuser with complete board member profile'

    def add_arguments(self, parser):
        parser.add_argument(
            '--noinput', 
            action='store_true',
            help='Do not prompt for input (requires all fields via arguments)',
        )
        parser.add_argument('--mrce_email', help='MRCE email address (@mrce.in)')
        parser.add_argument('--full_name', help='Full name')
        parser.add_argument('--designation', help='Designation (tpo, principal, coordinator, cell_member, hod, dean)')
        parser.add_argument('--phone_number', help='Phone number')
        parser.add_argument('--personal_email', help='Personal email address')

    def handle(self, *args, **options):
        """Handle the createsuperuser command"""
        
        if options['noinput']:
            # Non-interactive mode - all fields must be provided
            required_fields = ['mrce_email', 'full_name', 'designation', 'phone_number', 'personal_email']
            missing = [f for f in required_fields if not options.get(f)]
            
            if missing:
                raise CommandError(f"Missing required fields in non-interactive mode: {', '.join(missing)}")
            
            mrce_email = options['mrce_email']
            full_name = options['full_name']
            designation = options['designation']
            phone_number = options['phone_number']
            personal_email = options['personal_email']
            password = None  # Must be provided via stdin or --password
        else:
            # Interactive mode - prompt for each field
            self.stdout.write(self.style.SUCCESS('\n=== Creating Superuser (Board Member) ===\n'))
            
            # Get MRCE email
            while True:
                mrce_email = input('MRCE Email (@mrce.in): ').strip().lower()
                if not mrce_email:
                    self.stdout.write(self.style.ERROR('Email cannot be empty'))
                    continue
                if not mrce_email.endswith('@mrce.in'):
                    self.stdout.write(self.style.ERROR('Email must end with @mrce.in'))
                    continue
                if User.objects.filter(mrce_email=mrce_email).exists():
                    self.stdout.write(self.style.ERROR('User with this email already exists'))
                    continue
                break
            
            # Get full name
            while True:
                full_name = input('Full Name: ').strip()
                if full_name:
                    break
                self.stdout.write(self.style.ERROR('Full name cannot be empty'))
            
            # Get designation
            designation_choices = {
                '1': 'tpo',
                '2': 'principal',
                '3': 'coordinator',
                '4': 'cell_member',
                '5': 'hod',
                '6': 'dean'
            }
            
            self.stdout.write('\nDesignation Options:')
            self.stdout.write('1. TPO (Training & Placement Officer)')
            self.stdout.write('2. Principal')
            self.stdout.write('3. Coordinator')
            self.stdout.write('4. Cell Member')
            self.stdout.write('5. HOD (Head of Department)')
            self.stdout.write('6. Dean')
            
            while True:
                choice = input('Select designation (1-6): ').strip()
                if choice in designation_choices:
                    designation = designation_choices[choice]
                    break
                self.stdout.write(self.style.ERROR('Invalid choice. Please enter 1-6'))
            
            # Get phone number
            while True:
                phone_number = input('Phone Number: ').strip()
                if phone_number:
                    break
                self.stdout.write(self.style.ERROR('Phone number cannot be empty'))
            
            # Get personal email
            while True:
                personal_email = input('Personal Email: ').strip().lower()
                if personal_email and '@' in personal_email:
                    break
                self.stdout.write(self.style.ERROR('Please enter a valid email address'))
            
            # Get password
            while True:
                from getpass import getpass
                password = getpass('Password: ')
                password2 = getpass('Password (again): ')
                
                if password != password2:
                    self.stdout.write(self.style.ERROR("Passwords don't match"))
                    continue
                if len(password) < 8:
                    self.stdout.write(self.style.ERROR("Password must be at least 8 characters"))
                    continue
                break
        
        # Validate designation
        valid_designations = ['tpo', 'principal', 'coordinator', 'cell_member', 'hod', 'dean']
        if designation not in valid_designations:
            raise CommandError(f"Invalid designation. Must be one of: {', '.join(valid_designations)}")
        
        # Create user and profile in transaction
        try:
            with transaction.atomic():
                # Create superuser
                user = User.objects.create_superuser(
                    mrce_email=mrce_email,
                    password=password
                )
                
                # Create board member profile
                BoardMemberProfile.objects.create(
                    user=user,
                    full_name=full_name,
                    designation=designation,
                    phone_number=phone_number,
                    personal_email=personal_email
                )
                
                self.stdout.write(self.style.SUCCESS(f'\n✅ Superuser created successfully!'))
                self.stdout.write(self.style.SUCCESS(f'   Email: {mrce_email}'))
                self.stdout.write(self.style.SUCCESS(f'   Name: {full_name}'))
                self.stdout.write(self.style.SUCCESS(f'   Role: Board Member ({designation.upper()})'))
                self.stdout.write(self.style.SUCCESS(f'   Status: Active & Verified'))
                
        except ValidationError as e:
            raise CommandError(f'Validation error: {e}')
        except Exception as e:
            raise CommandError(f'Error creating superuser: {e}')
