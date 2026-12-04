from django import forms

from .models import Device


class DeviceFilterForm(forms.Form):
    search = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            "type": "search",
            "placeholder": "Search by name, ID, IP or location",
        }),
    )
    device_type = forms.ChoiceField(
        required=False,
        choices=[("", "All device types"), *Device.Type.choices],
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All statuses"), *Device.Status.choices],
    )
