from django import forms
from .models import User_Registration
import re


class UserRegistrationForm(forms.ModelForm):
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter your password'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'e.g. John@2024'})
    )

    class Meta:
        model = User_Registration
        fields = ['name', 'username', 'email', 'phone_number', 'address', 'password']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. John Smith'}),
            'username': forms.TextInput(attrs={'placeholder': 'e.g. john_smith'}),
            'email': forms.EmailInput(attrs={'placeholder': 'e.g. john@gmail.com'}),
            'phone_number': forms.TextInput(attrs={'placeholder': 'e.g. 9876543210'}),
            'address': forms.Textarea(attrs={
                'placeholder': 'e.g. 123 Main Street, New York',
                'rows': 2,
            }),
        }

    # ───────────────────────────────────────────────
    # 1. NAME — Only letters and spaces, no numbers
    # ───────────────────────────────────────────────
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if not name:
            raise forms.ValidationError("Full name is required.")
        if len(name.strip()) < 2:
            raise forms.ValidationError("Name must be at least 2 characters.")
        if not re.match(r'^[A-Za-z\s]+$', name):
            raise forms.ValidationError("Name can only contain letters and spaces.")
        if len(name.strip()) > 100:
            raise forms.ValidationError("Name cannot exceed 100 characters.")
        return name.strip()

    # ───────────────────────────────────────────────
    # 2. USERNAME — Letters and underscores only,
    #    must start with a letter, NO numbers
    # ───────────────────────────────────────────────
    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()

        if not username:
            raise forms.ValidationError("Username is required.")

        if len(username) < 3:
            raise forms.ValidationError("Username must be at least 3 characters long.")

        if len(username) > 30:
            raise forms.ValidationError("Username cannot exceed 30 characters.")

        # Must start with a letter
        if not username[0].isalpha():
            raise forms.ValidationError("Username must start with a letter.")

        # Only letters and underscores — NO numbers, NO special characters
        if not re.match(r'^[A-Za-z][A-Za-z_]*$', username):
            raise forms.ValidationError(
                "Username can only contain letters and underscores. Numbers and special characters are not allowed."
            )

        # No consecutive underscores
        if '__' in username:
            raise forms.ValidationError("Username cannot contain consecutive underscores.")

        # Cannot end with an underscore
        if username.endswith('_'):
            raise forms.ValidationError("Username cannot end with an underscore.")

        # Check uniqueness
        if User_Registration.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")

        return username

    # ───────────────────────────────────────────────
    # 3. EMAIL — Must start with a letter, proper
    #    format, no all-numeric local part
    # ───────────────────────────────────────────────
    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()

        if not email:
            raise forms.ValidationError("Email is required.")

        # Basic format check
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            raise forms.ValidationError("Enter a valid email address (e.g. john@gmail.com).")

        local_part = email.split('@')[0]
        domain_part = email.split('@')[1]

        # Local part must start with a letter
        if not local_part[0].isalpha():
            raise forms.ValidationError("Email must start with a letter, not a number or special character.")

        # Local part must contain at least one letter (no all-numeric emails like 12345@gmail.com)
        if not re.search(r'[a-zA-Z]', local_part):
            raise forms.ValidationError("Email address must contain letters, not just numbers.")

        # Domain must contain at least one letter (no IP-based domains)
        if not re.search(r'[a-zA-Z]', domain_part):
            raise forms.ValidationError("Email domain is not valid.")

        # No consecutive dots in local part
        if '..' in local_part:
            raise forms.ValidationError("Email cannot contain consecutive dots.")

        # Check uniqueness
        if User_Registration.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")

        return email

    # ───────────────────────────────────────────────
    # 4. PHONE NUMBER — Only digits, no alphabets,
    #    exactly 10 digits
    # ───────────────────────────────────────────────
    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if not phone:
            raise forms.ValidationError("Phone number is required.")

        # Exactly 10 digits
        if not re.match(r'^\d{10}$', phone):
            raise forms.ValidationError("Phone number must contain exactly 10 digits.")

        # Cannot be all same digit (e.g. 0000000000)
        if len(set(phone)) == 1:
            raise forms.ValidationError("Please enter a valid phone number.")

        return phone

    # ───────────────────────────────────────────────
    # 5. ADDRESS — Must be meaningful
    # ───────────────────────────────────────────────
    def clean_address(self):
        address = self.cleaned_data.get('address', '').strip()

        if not address:
            raise forms.ValidationError("Address is required.")

        if len(address) < 10:
            raise forms.ValidationError("Address must be at least 10 characters long.")

        if len(address) > 300:
            raise forms.ValidationError("Address cannot exceed 300 characters.")

        # Address must contain at least some letters
        if not re.search(r'[a-zA-Z]', address):
            raise forms.ValidationError("Address must contain letters, not just numbers or symbols.")

        return address

    # ───────────────────────────────────────────────
    # 6. PASSWORD — Strong password requirements
    # ───────────────────────────────────────────────
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if not password or not confirm_password:
            raise forms.ValidationError("Both password fields are required.")

        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")

        if len(password) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long.")

        if len(password) > 50:
            raise forms.ValidationError("Password cannot exceed 50 characters.")

        if not re.search(r'[A-Z]', password):
            raise forms.ValidationError("Password must include at least one uppercase letter (A-Z).")

        if not re.search(r'[a-z]', password):
            raise forms.ValidationError("Password must include at least one lowercase letter (a-z).")

        if not re.search(r'\d', password):
            raise forms.ValidationError("Password must include at least one number (0-9).")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise forms.ValidationError("Password must include at least one special character (!@#$%^&* etc.).")

        # No spaces in password
        if ' ' in password:
            raise forms.ValidationError("Password cannot contain spaces.")

        return cleaned_data

