from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings

from .media_serve import serve_media_with_range

urlpatterns = [
    path('admin/', admin.site.urls),
    path('staff/', include('staff_panel.urls')),
    path('chat/', include('chatbot.urls')),
    path('', include('content.urls')),
    path('', include('bookings.urls')),
    path('enquiries/', include('enquiries.urls')),
]

# Local development media serving with HTTP Range support (Production requires nginx/caddy reverse-proxy for /media/)
if settings.DEBUG:
    media_prefix = settings.MEDIA_URL.lstrip('/')
    urlpatterns += [
        re_path(rf'^{media_prefix}(?P<path>.*)$', serve_media_with_range, {'document_root': settings.MEDIA_ROOT}),
    ]

# Custom HTTP error handlers for unconfigured URLs, forbidden access, and server errors
handler404 = 'staff_panel.views.custom_404_view'
handler403 = 'staff_panel.views.custom_403_view'
handler500 = 'staff_panel.views.custom_500_view'





