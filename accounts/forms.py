from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Address, User


class AddressForm(forms.ModelForm):
    """Add or edit an address-book entry; the model fields carry the rules."""

    class Meta:
        model = Address
        fields = ["label", *Address.FIELDS]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            is_select = isinstance(field.widget, forms.Select)
            field.widget.attrs["class"] = (
                "select w-full" if is_select else "input w-full"
            )


class SignupForm(UserCreationForm):
    """Username, email, password and confirmation.

    The email is required so every new account can be recovered. An
    address already verified on another account is refused; one merely
    claimed by unverified accounts is accepted, so a typo or a squatter
    can never keep the real owner out. The widgets carry DaisyUI classes
    because plain Django forms own their own styling here.
    """

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        for field in self.fields.values():
            field.widget.attrs["class"] = "input w-full"

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.with_verified_email(email).exists():
            raise forms.ValidationError(
                "This email address is already verified on another account. "
                "If it's yours, sign in instead.",
                code="email_verified_elsewhere",
            )
        return email


class SignInForm(AuthenticationForm):
    """The stock authentication form, dressed in DaisyUI."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "input w-full"
