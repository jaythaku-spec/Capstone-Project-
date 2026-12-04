from django.db.models import Count, Q
from django.shortcuts import render
from django.views.decorators.http import require_safe

from .forms import DeviceFilterForm
from .models import Device


def inventory_context(request):
    filters = DeviceFilterForm(request.GET, label_suffix="")
    filters.is_valid()
    search = filters.cleaned_data.get("search", "")
    device_type = filters.cleaned_data.get("device_type", "")
    status = filters.cleaned_data.get("status", "")

    devices = Device.objects.all()
    if search:
        devices = devices.filter(
            Q(device_name__icontains=search) | Q(device_id__icontains=search)
            | Q(ip_address__icontains=search) | Q(location__icontains=search)
        )
    if device_type:
        devices = devices.filter(device_type=device_type)
    if status:
        devices = devices.filter(status=status)

    return {
        "devices": devices,
        "filters": filters,
        "filters_active": bool(search or device_type or status),
    }


@require_safe
def dashboard(request):
    totals = Device.objects.aggregate(
        total=Count("pk"),
        online=Count("pk", filter=Q(status=Device.Status.ONLINE)),
        offline=Count("pk", filter=Q(status=Device.Status.OFFLINE)),
        locations=Count("location", distinct=True),
    )
    return render(request, "devices/dashboard.html", {"totals": totals, **inventory_context(request)})


@require_safe
def device_list(request):
    return render(request, "devices/device_list.html", inventory_context(request))
