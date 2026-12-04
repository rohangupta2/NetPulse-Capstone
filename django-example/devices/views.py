from django.db.models import Count, Q
from django.shortcuts import render

from .forms import DeviceFilters
from .models import Device


def inventory_context(request):
    filters = DeviceFilters(request.GET or None)
    devices = Device.objects.all()
    values = {}
    if filters.is_bound:
        filters.is_valid()
        values = filters.cleaned_data
        if search := values.get("search"):
            devices = devices.filter(
                Q(device_name__icontains=search)
                | Q(device_id__icontains=search)
                | Q(ip_address__icontains=search)
                | Q(location__icontains=search)
            )
        if device_type := values.get("device_type"):
            devices = devices.filter(device_type=device_type)
        if status := values.get("status"):
            devices = devices.filter(status=status)
    return {
        "devices": list(devices),
        "filters": filters,
        "has_filters": any(values.values()),
    }


def dashboard(request):
    totals = Device.objects.aggregate(
        total=Count("pk"),
        online=Count("pk", filter=Q(status=Device.Status.ONLINE)),
        offline=Count("pk", filter=Q(status=Device.Status.OFFLINE)),
        locations=Count("location", distinct=True),
    )
    return render(request, "devices/dashboard.html", {
        **inventory_context(request), "totals": totals,
    })


def inventory(request):
    return render(request, "devices/device_list.html", inventory_context(request))
