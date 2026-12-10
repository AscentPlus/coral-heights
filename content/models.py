from django.core.validators import FileExtensionValidator
from django.db import models

from .image_utils import optimize_uploaded_image


class RoomType(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    short_description = models.TextField()
    long_description = models.TextField(
        blank=True,
        help_text="Fuller description shown in the room details modal. "
                  "Falls back to short_description if left blank."
    )
    base_price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    max_occupancy = models.IntegerField(default=2)
    bed_type = models.CharField(max_length=50, default='King')
    image_url = models.CharField(max_length=500, blank=True)
    image = models.ImageField(upload_to='room_types/', blank=True, null=True)
    display_order = models.IntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Room Type'
        verbose_name_plural = 'Room Types'

    def __str__(self):
        return self.name

    @property
    def room_count(self):
        return self.rooms.count()

    @property
    def display_image_url(self):
        if self.image:
            try:
                return self.image.url
            except ValueError:
                pass
        return self.image_url

    def save(self, *args, **kwargs):
        optimize_uploaded_image(self.image, max_dimension=1400)
        super().save(*args, **kwargs)


class Room(models.Model):
    room_type = models.ForeignKey(
        RoomType, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=20, unique=True)

    class Meta:
        ordering = ['room_number']
        verbose_name = 'Room'
        verbose_name_plural = 'Rooms'

    def __str__(self):
        return f"Room {self.room_number} ({self.room_type.name})"


DEFAULT_FACILITY_ICON = (
    '<circle cx="12" cy="12" r="9"/>'
    '<path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4"/>'
)

FACILITY_ICON_RULES = [
    # Smart Lock & Security
    (('lock', 'security', 'smart', 'key', 'safe'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6l7-3z"/>'
     '<circle cx="12" cy="11" r="1.75"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 12.75V15.5"/>'),

    # 24-Hour Reception / Concierge / Front Desk
    (('reception', 'concierge', 'front desk', 'check-in', '24-hour', '24 hour'),
     '<circle cx="9" cy="7.5" r="2"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M5.5 14a3.5 3.5 0 017 0"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 14h12v5H3z"/>'
     '<circle cx="18" cy="7" r="3.25"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M18 5.5V7l1 1"/>'),

    # Wheelchair / Accessibility
    (('wheelchair', 'accessibility', 'accessible', 'step-free', 'disabled'),
     '<circle cx="10.5" cy="4.5" r="1.5"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M10.5 7.5v5h5l2 5.5"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M10.5 10h3.5"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M13.5 15.5a4.5 4.5 0 11-5-4.47"/>'),

    # Coffee / Tea Maker
    (('coffee', 'tea', 'kettle', 'maker', 'beverage'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M6 8h9l1 11H5L6 8z"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M7.5 8V6.5a1.5 1.5 0 011.5-1.5h3a1.5 1.5 0 011.5 1.5V8"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M15.3 10h2.2a2 2 0 012 2v3a2 2 0 01-2 2h-1.8"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M6 10.5L3.5 9l1 2.5"/>'),

    # Quiet Rooms / Sleep / Soundproof
    (('quiet', 'sleep', 'soundproof', 'sound-insulated'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M20 14.5A8 8 0 1110.5 5a6.5 6.5 0 009.5 9.5z"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M15 4h3l-3 3h3"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M18.5 8.5h2.5l-2.5 2.5h2.5"/>'),

    # Lobby / Seating Area / Lounge
    (('lobby', 'seating', 'lounge', 'sofa', 'waiting'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M5 11V7.5A2.5 2.5 0 017.5 5h9A2.5 2.5 0 0119 7.5V11"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3.5 11a1.5 1.5 0 011.5 1.5V17h14v-4.5a1.5 1.5 0 013 0V18a1 1 0 01-1 1H3a1 1 0 01-1-1v-5.5A1.5 1.5 0 013.5 11z"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M6 19v2m12-2v2"/>'),

    # Banquet / Events / Conference Hall
    (('banquet', 'event', 'hall', 'conference', 'meeting', 'party'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M4 20h16M6 20v-7a6 6 0 0112 0v7"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 3v4M9 5h6"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M9.5 20v-4.5a2.5 2.5 0 015 0V20"/>'),

    # Laundry / Dry Cleaning / Ironing
    (('laundry', 'wash', 'dry clean', 'iron'),
     '<rect x="4" y="3" width="16" height="18" rx="2"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M4 7.5h16"/>'
     '<circle cx="7.5" cy="5.25" r="0.75"/>'
     '<circle cx="10.5" cy="5.25" r="0.75"/>'
     '<circle cx="12" cy="14" r="4"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M9.5 14c.8-.8 1.7-.8 2.5 0s1.7.8 2.5 0"/>'),

    # Restaurant / Thattukada / Dining / Breakfast
    (('restaurant', 'thattukada', 'dining', 'food', 'breakfast', 'kitchen', 'meal'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M6 3v7a2 2 0 002 2v9M4 3v4M8 3v4"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M16 3v18M16 3c2 0 3.5 2 3.5 5s-1.5 4-3.5 4"/>'),

    # Room Service / Housekeeping
    (('room service', 'housekeeping', 'bell', 'cleaning'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M4 17h16M6 17a6 6 0 0112 0"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 11V8m-2 0h4"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 20h18"/>'),

    # Wi-Fi / Internet
    (('wifi', 'wi-fi', 'internet', 'broadband'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.14 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0"/>'),

    # Parking / Valet / Car
    (('parking', 'valet', 'car', 'vehicle'),
     '<rect x="4" y="3" width="16" height="18" rx="3"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M9.5 16V8h3.5a2.5 2.5 0 010 5H9.5"/>'),

    # Elevator / Lift
    (('elevator', 'lift'),
     '<rect x="4" y="3" width="16" height="18" rx="2"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M9 10l3-3 3 3M9 14l3 3 3-3"/>'),

    # CCTV / Surveillance
    (('cctv', 'camera', 'surveillance'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 8h11l4 3-3 5H5l-2-8z"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M18 11l3-1v4l-3-1"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M7 16v4H4"/>'),

    # Power / Generator / EV Charging
    (('power', 'generator', 'backup', 'charging', 'ev'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M13 3L4 14h7l-1 7 9-11h-7l1-7z"/>'),

    # AC / Air Conditioning / Climate
    (('ac', 'air', 'cooling', 'climate'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9"/>'),

    # TV / Television / Entertainment
    (('tv', 'television', 'entertainment'),
     '<rect x="3" y="5" width="18" height="12" rx="2"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M8 20h8M12 17v3"/>'),

    # Pool / Swimming
    (('pool', 'swim'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 14c1.5 0 2-1.5 3.5-1.5S8.5 14 10 14s2-1.5 3.5-1.5S15.5 14 17 14s2-1.5 3.5-1.5"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 18c1.5 0 2-1.5 3.5-1.5S8.5 18 10 18s2-1.5 3.5-1.5S15.5 18 17 18s2-1.5 3.5-1.5"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M8 10V6a2 2 0 014 0v4M14 10V6a2 2 0 014 0v4"/>'),

    # Spa / Ayurveda / Wellness
    (('spa', 'ayurveda', 'wellness', 'massage'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M12 3c2.5 3 4 5.5 4 8a4 4 0 11-8 0c0-2.5 1.5-5 4-8z"/>'
     '<path stroke-linecap="round" stroke-linejoin="round" d="M5 14c2 0 4 1.5 5 4M19 14c-2 0-4 1.5-5 4"/>'),

    # Gym / Fitness
    (('gym', 'fitness', 'workout'),
     '<path stroke-linecap="round" stroke-linejoin="round" d="M6 8v8M18 8v8M3 10v4M21 10v4M6 12h12"/>'),
]

_KNOWN_AUTO_ICONS = {DEFAULT_FACILITY_ICON, *(svg for _, svg in FACILITY_ICON_RULES)}


def resolve_facility_icon(name):
    """Return an SVG inner-markup string matching the facility name."""
    name_lower = (name or '').lower()
    for keywords, svg_markup in FACILITY_ICON_RULES:
        if any(kw in name_lower for kw in keywords):
            return svg_markup
    return DEFAULT_FACILITY_ICON


class Facility(models.Model):
    name = models.CharField(max_length=100)
    description = models.CharField(
        max_length=160,
        blank=True,
        help_text="Short description displayed under the facility title",
    )
    icon_svg_d = models.TextField(
        blank=True,
        help_text="SVG markup or path d attribute (auto-assigned from name if left blank)")
    image = models.ImageField(
        upload_to='facilities/',
        blank=True,
        null=True,
        help_text="Optional photo for the homepage editorial facilities showcase",
    )
    display_order = models.IntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Facility'
        verbose_name_plural = 'Facilities'

    def __str__(self):
        return self.name

    @property
    def rendered_svg_content(self):
        content = (self.icon_svg_d or '').strip()
        if not content:
            content = resolve_facility_icon(self.name)
        if '<' in content:
            return content
        return f'<path stroke-linecap="round" stroke-linejoin="round" d="{content}" />'

    def save(self, *args, **kwargs):
        current = (self.icon_svg_d or '').strip()
        if not current or current in _KNOWN_AUTO_ICONS:
            self.icon_svg_d = resolve_facility_icon(self.name)
        optimize_uploaded_image(self.image, max_dimension=1200)
        super().save(*args, **kwargs)



class Attraction(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    distance_label = models.CharField(max_length=50, help_text="e.g. 1.5 km")
    image_url = models.CharField(max_length=500, blank=True)
    image = models.ImageField(upload_to='attractions/', blank=True, null=True)
    display_order = models.IntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Attraction'
        verbose_name_plural = 'Attractions'

    def __str__(self):
        return self.name

    @property
    def display_image_url(self):
        if self.image:
            try:
                return self.image.url
            except ValueError:
                pass
        return self.image_url

    def save(self, *args, **kwargs):
        optimize_uploaded_image(self.image, max_dimension=1200)
        super().save(*args, **kwargs)



class ContactInformation(models.Model):
    primary_phone = models.CharField(
        max_length=50, default='+91 9496200777', help_text="Main mobile contact number")
    landline_1 = models.CharField(
        max_length=50, default='0477-2278554', blank=True, help_text="Landline phone number 1")
    landline_2 = models.CharField(
        max_length=50, default='0477-2278555', blank=True, help_text="Landline phone number 2")
    whatsapp_number = models.CharField(
        max_length=50, default='+919496200777', help_text="WhatsApp number (e.g. +919496200777)")
    email = models.EmailField(
        default='info@hotelcoralheights.com', help_text="Hotel email address")
    facebook_url = models.URLField(
        default='https://www.facebook.com/CoralHeightsAmbalapuzha', blank=True, help_text="Facebook page URL")
    instagram_url = models.URLField(
        default='https://www.instagram.com/hotel_coralheights/', blank=True, help_text="Instagram page URL")
    youtube_url = models.URLField(
        default='https://www.youtube.com/channel/UC3ImXmsMO5f2UoRy7Au3sTw', blank=True, help_text="YouTube channel URL")
    address_line_1 = models.CharField(
        max_length=200, default='Hotel Coral Heights')
    address_line_2 = models.CharField(
        max_length=200, default='Ambalapuzha, Alappuzha')
    address_line_3 = models.CharField(
        max_length=200, default='Kerala — 688 561')

    class Meta:
        verbose_name = 'Contact Information'
        verbose_name_plural = 'Contact Information Settings'

    def __str__(self):
        return "Hotel Contact & Social Settings"

    @property
    def primary_phone_clean(self):
        return self.primary_phone.replace(' ', '').replace('-', '')

    @property
    def whatsapp_url(self):
        clean_num = ''.join(filter(str.isdigit, self.whatsapp_number))
        return f"https://wa.me/{clean_num}"


HOME_GALLERY_MAX = 7


class GalleryImage(models.Model):
    MEDIA_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
    ]
    ORIENTATION_CHOICES = [
        ('landscape', 'Landscape'),
        ('portrait', 'Portrait'),
    ]

    title = models.CharField(
        max_length=150, blank=True, help_text="Optional caption or title")
    media_type = models.CharField(
        max_length=10,
        choices=MEDIA_TYPE_CHOICES,
        default='image',
    )
    image = models.ImageField(
        upload_to='gallery/',
        width_field='image_width',
        height_field='image_height',
        blank=True,
        null=True,
    )
    image_width = models.PositiveIntegerField(blank=True, null=True, editable=False)
    image_height = models.PositiveIntegerField(blank=True, null=True, editable=False)
    video = models.FileField(
        upload_to='gallery/videos/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'webm'])],
    )
    video_orientation = models.CharField(
        max_length=10,
        choices=ORIENTATION_CHOICES,
        default='landscape',
        help_text="Orientation for uploaded videos (landscape or portrait).",
    )
    show_on_home = models.BooleanField(
        default=False,
        help_text=f"Show this item in the homepage gallery section (max {HOME_GALLERY_MAX})."
    )
    display_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', '-created_at']
        verbose_name = 'Gallery Item'
        verbose_name_plural = 'Gallery Items'

    def __str__(self):
        return self.title or f"Gallery Item #{self.id}"

    @property
    def is_video(self):
        return self.media_type == 'video' and bool(self.video)

    @property
    def media_url(self):
        if self.is_video:
            return self.video.url
        return self.image.url if self.image else ''

    @property
    def is_portrait(self):
        if self.media_type == 'video':
            return self.video_orientation == 'portrait'
        if self.image_width and self.image_height:
            return self.image_height > self.image_width
        try:
            return bool(self.image and self.image.height > self.image.width)
        except Exception:
            return False

    def save(self, *args, **kwargs):
        if self.media_type == 'image' and self.image:
            optimize_uploaded_image(self.image, max_dimension=1600)
        super().save(*args, **kwargs)
