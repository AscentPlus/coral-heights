import logging

from django.core.cache import cache
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.urls import reverse
from .models import RoomType, Facility, Attraction, ContactInformation, GalleryImage, HOME_GALLERY_MAX
from hotel_info.models import HotelInfo, RestaurantInfo, MenuCategory, NearbyPlace

logger = logging.getLogger(__name__)
HOME_CONTEXT_CACHE_KEY = 'content:home_public_context:v1'
HOME_CONTEXT_CACHE_TTL = 300


def _build_facilities_showcase_images(facilities, transit_places, medical_places):
    """
    Build up to 6 side showcase photos (3 left, 3 right) for selected facilities,
    transit points, and medical centres. Prioritizes admin-uploaded images and
    fills remaining slots with curated photos for key places.
    """
    slot_configs = [
        {'side': 'left', 'axis': 'y', 'direction': 1, 'offset_class': 'lg:mr-6', 'aspect_class': 'aspect-[4/3]'},
        {'side': 'right', 'axis': 'x', 'direction': 1, 'offset_class': 'lg:ml-6', 'aspect_class': 'aspect-[4/3]'},
        {'side': 'left', 'axis': 'x', 'direction': -1, 'offset_class': 'lg:ml-8', 'aspect_class': 'aspect-[5/4]'},
        {'side': 'right', 'axis': 'y', 'direction': 1, 'offset_class': 'lg:mr-8', 'aspect_class': 'aspect-[5/4]'},
        {'side': 'left', 'axis': 'y', 'direction': -1, 'offset_class': 'lg:mr-4', 'aspect_class': 'aspect-[4/3]'},
        {'side': 'right', 'axis': 'x', 'direction': -1, 'offset_class': 'lg:ml-4', 'aspect_class': 'aspect-[4/3]'},
    ]

    uploaded = []
    seen_keys = set()
    for fac in facilities:
        if getattr(fac, 'image', None):
            uploaded.append({'src': fac.image.url, 'alt': fac.name})
            seen_keys.add(('facility', fac.id))
    for place in (*transit_places, *medical_places):
        if getattr(place, 'image', None):
            uploaded.append({'src': place.image.url, 'alt': place.name})
            seen_keys.add(('place', place.id))

    def _find_facility(keywords, default_label):
        for fac in facilities:
            if ('facility', fac.id) in seen_keys:
                continue
            if any(k in fac.name.lower() for k in keywords):
                seen_keys.add(('facility', fac.id))
                return fac.name
        return default_label

    def _find_place(places, keywords, default_label):
        for p in places:
            if ('place', p.id) not in seen_keys and any(k in p.name.lower() for k in keywords):
                seen_keys.add(('place', p.id))
                return p.name
        for p in places:
            if ('place', p.id) not in seen_keys:
                seen_keys.add(('place', p.id))
                return p.name
        return default_label

    curated_defaults = [
        {
            'src': '/static/images/banquet-bg.jpg',
            'alt': _find_facility(['banquet', 'hall', 'conference'], 'Banquet Facilities'),
        },
        {
            'src': '/static/images/parallax_1.jpg',
            'alt': _find_facility(['restaurant', 'thattukada', 'dining'], 'Restaurant & Thattukada'),
        },
        {
            'src': 'https://images.unsplash.com/photo-1474487548417-781cb71495f3?w=700&q=80&auto=format&fit=crop',
            'alt': _find_place(transit_places, ['railway', 'train', 'station'], 'Nearby Railway Station'),
        },
        {
            'src': 'https://images.unsplash.com/photo-1586773860418-d37222d8fce3?w=700&q=80&auto=format&fit=crop',
            'alt': _find_place(medical_places, ['hospital', 'medical', 'clinic'], 'Nearby Medical Centre'),
        },
        {
            'src': '/static/images/hero-poster.webp',
            'alt': _find_facility(['lobby', 'lounge', 'reception'], 'Lobby Seating Area'),
        },
        {
            'src': 'https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?w=700&q=80&auto=format&fit=crop',
            'alt': _find_place(transit_places, ['bus', 'stand', 'airport'], 'Nearby Bus Stand'),
        },
    ]

    combined = (uploaded + curated_defaults)[:len(slot_configs)]
    return [{**item, **cfg} for item, cfg in zip(combined, slot_configs)]


def _get_home_public_context():
    try:
        cached = cache.get(HOME_CONTEXT_CACHE_KEY)
        if cached is not None:
            return cached
    except Exception:
        cached = None

    room_types = list(RoomType.objects.prefetch_related('rooms').all())
    facilities = list(Facility.objects.all())
    transit_places = list(
        NearbyPlace.objects.filter(
            place_type__in=[
                NearbyPlace.PLACE_TYPE_RAILWAY,
                NearbyPlace.PLACE_TYPE_BUS,
                NearbyPlace.PLACE_TYPE_AIRPORT,
            ]
        ).order_by('display_order', 'distance_km', 'id')
    )
    medical_places = list(
        NearbyPlace.objects.filter(
            place_type__in=[
                NearbyPlace.PLACE_TYPE_HOSPITAL,
                NearbyPlace.PLACE_TYPE_PHARMACY,
            ]
        ).order_by('display_order', 'distance_km', 'id')
    )
    facilities_showcase_images = _build_facilities_showcase_images(
        facilities, transit_places, medical_places
    )
    attractions = list(Attraction.objects.all())
    hotel_info = HotelInfo.objects.first()
    restaurant_info = RestaurantInfo.objects.first()
    contact_info = ContactInformation.objects.first()
    gallery_images = list(GalleryImage.objects.filter(show_on_home=True)[:HOME_GALLERY_MAX])

    context = {
        'room_types': room_types,
        'facilities': facilities,
        'transit_places': transit_places,
        'medical_places': medical_places,
        'facilities_left_images': [i for i in facilities_showcase_images if i['side'] == 'left'],
        'facilities_right_images': [i for i in facilities_showcase_images if i['side'] == 'right'],
        'facilities_showcase_images': facilities_showcase_images,
        'attractions': attractions,
        'hotel_info': hotel_info,
        'restaurant_info': restaurant_info,
        'contact_info': contact_info,
        'gallery_images': gallery_images,
    }
    try:
        cache.set(HOME_CONTEXT_CACHE_KEY, context, HOME_CONTEXT_CACHE_TTL)
    except Exception as exc:
        logger.warning("Failed to cache home public context: %s", exc)
    return context


def home_view(request):
    enquiry_errors = request.session.pop('enquiry_errors', None)
    enquiry_data = request.session.pop('enquiry_data', None)

    context = {
        **_get_home_public_context(),
        'enquiry_errors': enquiry_errors,
        'enquiry_data': enquiry_data or {},
    }
    return render(request, 'content/home.html', context)


def room_detail_view(request, slug):
    room_type = get_object_or_404(RoomType, slug=slug)
    facilities = Facility.objects.all()
    hotel_info = HotelInfo.objects.first()
    contact_info = ContactInformation.objects.first()
    other_rooms = RoomType.objects.exclude(id=room_type.id)[:3]

    check_in = request.GET.get('check_in', '').strip()
    check_out = request.GET.get('check_out', '').strip()
    adults = request.GET.get('adults', '2').strip()
    children = request.GET.get('children', '0').strip()

    context = {
        'room_type': room_type,
        'facilities': facilities,
        'hotel_info': hotel_info,
        'contact_info': contact_info,
        'other_rooms': other_rooms,
        'check_in': check_in,
        'check_out': check_out,
        'adults': adults,
        'children': children,
    }
    return render(request, 'content/room_detail.html', context)


def dining_view(request):
    restaurant_info = RestaurantInfo.objects.first()
    categories = MenuCategory.objects.prefetch_related('items').order_by('display_order')
    contact_info = ContactInformation.objects.first()

    context = {
        'restaurant_info': restaurant_info,
        'categories': categories,
        'contact_info': contact_info,
    }
    return render(request, 'content/dining.html', context)


def gallery_view(request):
    gallery_images = GalleryImage.objects.all()
    contact_info = ContactInformation.objects.first()
    return render(request, 'content/gallery.html', {
        'gallery_images': gallery_images,
        'contact_info': contact_info,
    })


def events_view(request):
    return redirect('/#events')


def location_view(request):
    contact_info = ContactInformation.objects.first()
    hotel_info = HotelInfo.objects.first()
    transit_places = NearbyPlace.objects.filter(
        place_type__in=['railway_station', 'bus_stand', 'airport']
    ).order_by('display_order')
    essential_places = NearbyPlace.objects.exclude(
        place_type__in=['railway_station', 'bus_stand', 'airport']
    ).order_by('display_order')
    attractions = Attraction.objects.all().order_by('display_order')

    context = {
        'contact_info': contact_info,
        'hotel_info': hotel_info,
        'transit_places': transit_places,
        'essential_places': essential_places,
        'attractions': attractions,
    }
    return render(request, 'content/location.html', context)


def sitemap_view(request):
    base_url = request.build_absolute_uri('/')[:-1]
    room_types = RoomType.objects.all()

    urls = [
        f"{base_url}{reverse('content:home')}",
        f"{base_url}{reverse('content:dining')}",
        f"{base_url}{reverse('content:gallery')}",
        f"{base_url}{reverse('content:location')}",
        f"{base_url}{reverse('bookings:booking_page')}",
    ]
    for rt in room_types:
        urls.append(f"{base_url}{reverse('content:room_detail', kwargs={'slug': rt.slug})}")

    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    for url in urls:
        xml.append('  <url>')
        xml.append(f'    <loc>{url}</loc>')
        xml.append('    <changefreq>weekly</changefreq>')
        xml.append('  </url>')
    xml.append('</urlset>')

    return HttpResponse('\n'.join(xml), content_type='application/xml')


def robots_txt_view(request):
    sitemap_url = request.build_absolute_uri(reverse('content:sitemap'))
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /staff/',
        'Disallow: /chat/',
        'Disallow: /enquiries/',
        'Disallow: /availability/',
        'Disallow: /bookings/',
        '',
        f'Sitemap: {sitemap_url}',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


def llms_txt_view(request):
    base_url = request.build_absolute_uri('/')[:-1]
    room_types = RoomType.objects.all()
    lines = [
        '# Hotel Coral Heights',
        '',
        '> Boutique 4-star heritage hotel in Ambalapuzha, Alappuzha, Kerala, near Sree Krishna Swamy Temple and Kerala backwaters.',
        '',
        '## Key Pages',
        f"- [Home]({base_url}{reverse('content:home')}): Overview, rooms, facilities, events, and gallery",
        f"- [Book a Stay]({base_url}{reverse('bookings:booking_page')}): Check room availability and reserve online",
        f"- [Restaurant & Dining]({base_url}{reverse('content:dining')}): The Pepper Tree Restaurant and menu",
        f"- [Gallery]({base_url}{reverse('content:gallery')}): Photos and videos of rooms, dining, and property",
        f"- [Location & Directions]({base_url}{reverse('content:location')}): How to reach us and nearby attractions",
    ]
    if room_types.exists():
        lines.extend(['', '## Rooms & Suites'])
        for rt in room_types:
            lines.append(
                f"- [{rt.name}]({base_url}{reverse('content:room_detail', kwargs={'slug': rt.slug})}): {rt.short_description}"
            )
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')
