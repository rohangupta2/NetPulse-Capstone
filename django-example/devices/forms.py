from django import forms

from .models import Device


class DeviceFilters(forms.Form):
    search = forms.CharField(
        max_length=100,
        required=False,
        label="Search",
        widget=forms.TextInput(attrs={
            "type": "search",
            "placeholder": "Search by name, ID, IP or location",
        }),
    )
    device_type = forms.ChoiceField(
        required=False,
        label="Device type",
        choices=[("", "All types"), *Device.Type.choices],
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All statuses"), *Device.Status.choices],
    )
