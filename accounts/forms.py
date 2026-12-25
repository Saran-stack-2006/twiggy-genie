from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Profile
from .rules import ALLERGENS, CITY_CENTRES


class ProfileForm(forms.ModelForm):
    city = forms.ChoiceField(choices=[(c, c) for c in CITY_CENTRES])
    allergens = forms.MultipleChoiceField(
        choices=[(a, a.replace("_", " ")) for a in ALLERGENS],
        widget=forms.CheckboxSelectMultiple, required=False)

    class Meta:
        model = Profile
        fields = ["address", "city", "diet", "allergens", "budget"]

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.lat, profile.lng = CITY_CENTRES[profile.city]  # city centre stands in for the address
        if commit:
            profile.save()
        return profile


class SignupForm(UserCreationForm):
    pass