from django.test import TestCase


class HomePageHeroVideoTestCase(TestCase):
    """Tests for the hero section video replacement."""

    def test_home_page_renders_video_element(self):
        """The home page contains a <video> element with required attributes."""
        import re
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('<video', content)
        self.assertIn('muted', content)
        self.assertIn('loop', content)
        self.assertIn('playsinline', content)
        video_tag = content.split('<video')[1].split('>')[0]
        # Ensure 'controls' attribute is not present (controlslist is allowed)
        self.assertIsNone(re.search(r'\bcontrols\b(?!list)', video_tag))

    def test_hero_has_sr_only_h1(self):
        """The hero section has a visually hidden <h1> for SEO and accessibility."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('sr-only', content)
        self.assertIn('Hotel Coral Heights', content)
        # Verify the h1 tag has sr-only class
        self.assertIn('<h1 class="sr-only">', content)

    def test_old_hero_text_removed(self):
        """The old hero text content is no longer present."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertNotIn('Feel Happy', content)
        self.assertNotIn('Feel Safe', content)
        self.assertNotIn('At the Heights', content)
        self.assertNotIn('Hospitality combines with modern luxury', content)
        # The "Ambalapuzha · Alappuzha · Kerala" eyebrow line should be gone
        self.assertNotIn('Ambalapuzha · Alappuzha · Kerala', content)

    def test_hero_video_has_poster(self):
        """The video element references a poster image."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('hero-poster.webp', content)

    def test_hero_section_uses_alpine_component(self):
        """The hero section uses the heroVideo Alpine component."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('x-data="heroVideo"', content)

    def test_availability_widget_still_present(self):
        """The availability widget section exists and is bound to availabilityWidget."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('id="availability"', content)
        self.assertIn('availabilityWidget', content)

    def test_hero_video_ambient_presentation(self):
        """Hero video plays ambiently without intrusive controls."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('x-data="heroVideo"', content)
        self.assertNotIn('togglePlay', content)
        self.assertNotIn('toggleMute', content)

    def test_guest_essentials_outside_hero(self):
        """Verified guest essentials (check-in/out, parking, cancellation) are rendered."""
        response = self.client.get('/')
        content = response.content.decode()
        self.assertIn('Check-in', content)
        self.assertIn('Check-out', content)
        self.assertIn('Parking', content)
        self.assertIn('Cancellation', content)


class ShareableDetailPagesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        from content.models import RoomType, Attraction
        from hotel_info.models import RestaurantInfo, MenuCategory, MenuItem, NearbyPlace
        cls.room = RoomType.objects.create(
            name="Deluxe Heritage Room",
            slug="deluxe-heritage-room",
            base_price_per_night=3500.00,
            max_occupancy=3,
            short_description="Spacious heritage room."
        )
        cls.restaurant = RestaurantInfo.objects.create(
            name="The Pepper Tree",
            cuisine_description="Authentic Kerala cuisine",
            breakfast_hours="7:30 AM – 10:00 AM",
            dinner_hours="7:30 PM – 10:30 PM"
        )
        cls.cat = MenuCategory.objects.create(name="Kerala Delicacies", display_order=1)
        cls.item = MenuItem.objects.create(
            category=cls.cat,
            name="Karimeen Pollichathu",
            price=450.00,
            is_veg=False,
            is_available=True
        )
        cls.station = NearbyPlace.objects.create(
            place_type="railway_station",
            name="Ambalapuzha Railway Station",
            distance_km=0.75,
            travel_time="2 min by auto"
        )
        cls.attraction = Attraction.objects.create(
            name="Sree Krishna Temple",
            description="Ancient temple famous for Palpayasam.",
            distance_label="1.5 km",
            display_order=1
        )

    def test_room_detail_page_renders_verified_info(self):
        response = self.client.get(f'/rooms/{self.room.slug}/?check_in=2026-12-01&check_out=2026-12-03&adults=2')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("Deluxe Heritage Room", content)
        self.assertIn("3 Guests", content)
        self.assertIn("₹3500", content)
        # Check booking button preserves query parameters
        self.assertIn("check_in=2026-12-01", content)
        self.assertIn("check_out=2026-12-03", content)
        self.assertIn("adults=2", content)

    def test_dining_page_renders_hours_and_menu(self):
        response = self.client.get('/dining/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("The Pepper Tree", content)
        self.assertIn("7:30 AM – 10:00 AM", content)
        self.assertIn("Karimeen Pollichathu", content)
        self.assertIn("₹450", content)

    def test_events_navigation_and_redirect(self):
        """Events in navbar links directly to home event section, and /events/ redirects there."""
        home_resp = self.client.get('/')
        self.assertEqual(home_resp.status_code, 200)
        home_content = home_resp.content.decode()
        self.assertIn('#events', home_content)
        self.assertIn('id="events"', home_content)
        self.assertIn("Plan Your Event", home_content)
        self.assertIn("id_contact_phone", home_content)

        # Legacy URL redirect to homepage section
        events_resp = self.client.get('/events/')
        self.assertRedirects(events_resp, '/#events', status_code=302, target_status_code=200)

    def test_location_page_renders_transit_and_address(self):
        response = self.client.get('/location/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("Location &amp; How to Reach", content)
        self.assertIn("Ambalapuzha Railway Station", content)
        self.assertIn("0.75 km", content)
        self.assertIn("Sree Krishna Temple", content)
        self.assertIn("1.5 km", content)
        self.assertIn('class="bg-watermark subpage"', content)

    def test_sitemap_xml(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/xml')
        content = response.content.decode()
        self.assertIn('<urlset', content)
        self.assertIn('/rooms/deluxe-heritage-room/', content)
        self.assertIn('/dining/', content)
        self.assertIn('/location/', content)

    def test_robots_txt(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        content = response.content.decode()
        self.assertIn('User-agent: *', content)
        self.assertIn('Allow: /', content)
        self.assertIn('Disallow: /admin/', content)
        self.assertIn('Disallow: /staff/', content)
        self.assertIn('Disallow: /bookings/', content)
        self.assertIn('Sitemap: http://testserver/sitemap.xml', content)

    def test_llms_txt(self):
        response = self.client.get('/llms.txt')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        content = response.content.decode()
        self.assertIn('# Hotel Coral Heights', content)
        self.assertIn('/rooms/deluxe-heritage-room/', content)
        self.assertIn('/dining/', content)

    def test_home_seo_tags_and_youtube_link(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('property="og:title"', content)
        self.assertIn('property="og:image"', content)
        self.assertIn('name="twitter:card"', content)
        self.assertIn('https://www.youtube.com/channel/UC3ImXmsMO5f2UoRy7Au3sTw', content)
        self.assertIn('aria-label="Hotel Coral Heights Home"', content)
        self.assertIn('alt="Hotel Coral Heights"', content)


class UnusedImageCleanupTestCase(TestCase):
    """Tests that replaced, cleared, or deleted model images are removed from disk."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        from django.test import override_settings

        super().setUpClass()
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()

        def _cleanup():
            cls._media_override.disable()
            shutil.rmtree(cls._temp_media, ignore_errors=True)

        cls.addClassCleanup(_cleanup)

    def _make_image(self, name):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        buf = BytesIO()
        Image.new('RGB', (40, 40), color='navy').save(buf, 'jpeg')
        buf.seek(0)
        return SimpleUploadedFile(name, buf.read(), content_type='image/jpeg')

    def test_room_type_image_cleanup_on_replace_clear_and_delete(self):
        import os
        from content.models import RoomType

        rt = RoomType.objects.create(
            name='Cleanup Suite',
            slug='cleanup-suite',
            base_price_per_night=5000,
            short_description='Test room',
            image=self._make_image('first.jpg'),
        )
        first_path = rt.image.path
        self.assertTrue(os.path.exists(first_path))

        # Replace image -> first file should be deleted
        rt.image = self._make_image('second.jpg')
        rt.save()
        second_path = rt.image.path
        self.assertFalse(os.path.exists(first_path))
        self.assertTrue(os.path.exists(second_path))

        # Delete model -> second file should be deleted
        rt.delete()
        self.assertFalse(os.path.exists(second_path))

    def test_attraction_image_cleanup_on_clear_and_delete(self):
        import os
        from content.models import Attraction

        att = Attraction.objects.create(
            name='Cleanup Beach',
            description='Test attraction',
            distance_label='2 km',
            image=self._make_image('att1.jpg'),
        )
        att_path = att.image.path
        self.assertTrue(os.path.exists(att_path))

        # Clear image -> file should be deleted
        att.image = ''
        att.save()
        self.assertFalse(os.path.exists(att_path))

        # Assign new image and delete attraction -> file should be deleted
        att.image = self._make_image('att2.jpg')
        att.save()
        att_path_2 = att.image.path
        self.assertTrue(os.path.exists(att_path_2))
        att.delete()
        self.assertFalse(os.path.exists(att_path_2))

    def test_facility_and_nearby_place_image_cleanup(self):
        import os
        from content.models import Facility
        from hotel_info.models import NearbyPlace

        fac = Facility.objects.create(name='Pool', image=self._make_image('fac1.jpg'))
        fac_path_1 = fac.image.path
        self.assertTrue(os.path.exists(fac_path_1))
        fac.image = self._make_image('fac2.jpg')
        fac.save()
        fac_path_2 = fac.image.path
        self.assertFalse(os.path.exists(fac_path_1))
        self.assertTrue(os.path.exists(fac_path_2))
        fac.delete()
        self.assertFalse(os.path.exists(fac_path_2))

        place = NearbyPlace.objects.create(
            place_type=NearbyPlace.PLACE_TYPE_RAILWAY,
            name='Test Station',
            distance_km='1.20',
            image=self._make_image('place1.jpg'),
        )
        place_path_1 = place.image.path
        self.assertTrue(os.path.exists(place_path_1))
        place.image = ''
        place.save()
        self.assertFalse(os.path.exists(place_path_1))
        place.image = self._make_image('place2.jpg')
        place.save()
        place_path_2 = place.image.path
        place.delete()
        self.assertFalse(os.path.exists(place_path_2))


class GalleryFeatureTestCase(TestCase):
    """Tests for the About section, Gallery homepage cap (7), /gallery/ page, and GalleryImage cleanup."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        from django.test import override_settings

        super().setUpClass()
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()

        def _cleanup():
            cls._media_override.disable()
            shutil.rmtree(cls._temp_media, ignore_errors=True)

        cls.addClassCleanup(_cleanup)

    def _make_image(self, name, size=(120, 80)):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        buf = BytesIO()
        Image.new('RGB', size, color='teal').save(buf, 'jpeg')
        buf.seek(0)
        return SimpleUploadedFile(name, buf.read(), content_type='image/jpeg')

    def test_about_and_gallery_sections_and_home_cap(self):
        from content.models import GalleryImage, HOME_GALLERY_MAX
        from staff_panel.forms import GalleryImageForm

        # Create 8 gallery images; 7 featured on home, 8th not featured
        for i in range(HOME_GALLERY_MAX):
            size = (80, 120) if i == 4 else (120, 80)
            GalleryImage.objects.create(
                title=f"Photo {i + 1}",
                image=self._make_image(f"gal_{i + 1}.jpg", size=size),
                show_on_home=True,
                display_order=i + 1,
            )

        extra = GalleryImage.objects.create(
            title="Photo 8",
            image=self._make_image("gal_8.jpg"),
            show_on_home=False,
            display_order=8,
        )

        # Form should reject an 8th show_on_home=True image
        form = GalleryImageForm(
            data={'title': 'Overflow', 'media_type': 'image', 'show_on_home': True, 'display_order': 9},
            files={'image': self._make_image('gal_9.jpg')},
        )
        self.assertFalse(form.is_valid())
        self.assertIn('show_on_home', form.errors)

        # Home page renders About section + max 7 gallery images + View Full Gallery button
        home_resp = self.client.get('/')
        self.assertEqual(home_resp.status_code, 200)
        home_html = home_resp.content.decode()
        self.assertIn('id="about"', home_html)
        self.assertIn('id="gallery"', home_html)
        self.assertIn('/gallery/', home_html)
        self.assertIn('Photo 7', home_html)
        self.assertNotIn('Photo 8', home_html)

        # Full gallery page renders all 8 images
        gal_resp = self.client.get('/gallery/')
        self.assertEqual(gal_resp.status_code, 200)
        gal_html = gal_resp.content.decode()
        self.assertIn('Photo 1', gal_html)
        self.assertIn('Photo 8', gal_html)

        # Deleting a gallery image deletes its file from disk
        import os
        extra_path = extra.image.path
        self.assertTrue(os.path.exists(extra_path))
        extra.delete()
        self.assertFalse(os.path.exists(extra_path))

    def test_gallery_video_landscape_and_portrait(self):
        import os
        from django.core.files.uploadedfile import SimpleUploadedFile
        from staff_panel.forms import GalleryImageForm

        # Video upload requires a video file when media_type='video'
        bad_form = GalleryImageForm(
            data={'title': 'Missing Video', 'media_type': 'video', 'video_orientation': 'landscape', 'display_order': 1},
        )
        self.assertFalse(bad_form.is_valid())
        self.assertIn('video', bad_form.errors)

        landscape_form = GalleryImageForm(
            data={'title': 'Lobby Tour', 'media_type': 'video', 'video_orientation': 'landscape', 'show_on_home': True, 'display_order': 1},
            files={'video': SimpleUploadedFile('lobby.mp4', b'fake-mp4-data', content_type='video/mp4')},
        )
        self.assertTrue(landscape_form.is_valid(), landscape_form.errors)
        landscape_item = landscape_form.save()

        portrait_form = GalleryImageForm(
            data={'title': 'Suite Reel', 'media_type': 'video', 'video_orientation': 'portrait', 'show_on_home': True, 'display_order': 2},
            files={'video': SimpleUploadedFile('suite.mp4', b'fake-mp4-data', content_type='video/mp4')},
        )
        self.assertTrue(portrait_form.is_valid(), portrait_form.errors)
        portrait_item = portrait_form.save()

        self.assertTrue(landscape_item.is_video)
        self.assertFalse(landscape_item.is_portrait)
        self.assertTrue(portrait_item.is_video)
        self.assertTrue(portrait_item.is_portrait)

        home_html = self.client.get('/').content.decode()
        self.assertIn('data-gallery-type="video"', home_html)
        self.assertIn('md:row-span-2', home_html)

        gal_html = self.client.get('/gallery/').content.decode()
        self.assertIn('aspect-video', gal_html)
        self.assertIn('aspect-[9/16]', gal_html)

        # Deleting a video item removes its video file from disk
        video_path = portrait_item.video.path
        self.assertTrue(os.path.exists(video_path))
        portrait_item.delete()
        self.assertFalse(os.path.exists(video_path))
        landscape_item.delete()

    def test_gallery_image_dimensions_saved_and_r2_storage_smoke(self):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from storages.backends.s3 import S3Storage
        from content.models import GalleryImage

        buf = io.BytesIO()
        Image.new('RGB', (40, 80), color=(0, 128, 128)).save(buf, format='PNG')
        portrait_file = SimpleUploadedFile('tall.png', buf.getvalue(), content_type='image/png')

        item = GalleryImage.objects.create(title='Tall Photo', media_type='image', image=portrait_file)
        self.assertEqual(item.image_width, 40)
        self.assertEqual(item.image_height, 80)
        self.assertTrue(item.is_portrait)
        item.delete()

        # Verify S3Storage accepts the R2 option set and generates clean custom-domain URLs
        storage = S3Storage(
            bucket_name='test-bucket',
            endpoint_url='https://example.r2.cloudflarestorage.com',
            access_key='test-key',
            secret_key='test-secret',
            region_name='auto',
            signature_version='s3v4',
            location='media',
            file_overwrite=False,
            default_acl=None,
            querystring_auth=False,
            custom_domain='assets.myresidents.in',
        )
        self.assertEqual(storage.url('gallery/tall.png'), 'https://assets.myresidents.in/media/gallery/tall.png')


class FacilitiesEditorialSectionTestCase(TestCase):
    """Tests for the editorial Facilities + Transit & Medical Centres section with parallax."""

    def test_home_facilities_includes_transit_medical_and_mixed_parallax(self):
        from content.models import Facility
        from hotel_info.models import NearbyPlace

        Facility.objects.create(
            name='Banquet Facilities',
            description='Spacious hall for celebrations',
            display_order=1,
        )
        NearbyPlace.objects.create(
            place_type=NearbyPlace.PLACE_TYPE_RAILWAY,
            name='Ambalapuzha Railway Station',
            distance_km='0.75',
            travel_time='2 min',
            display_order=1,
        )
        NearbyPlace.objects.create(
            place_type=NearbyPlace.PLACE_TYPE_HOSPITAL,
            name='Surya Hospital',
            distance_km='0.20',
            travel_time='1 min',
            display_order=2,
        )
        NearbyPlace.objects.create(
            place_type=NearbyPlace.PLACE_TYPE_OTHER,
            name='VB Cinemas',
            distance_km='1.00',
            display_order=3,
        )

        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()

        self.assertIn('Banquet Facilities', html)
        self.assertIn('Ambalapuzha Railway Station', html)
        self.assertIn('Surya Hospital', html)
        self.assertNotIn('VB Cinemas', resp.context['transit_places'])
        self.assertNotIn('VB Cinemas', resp.context['medical_places'])

        # Mixed vertical and horizontal parallax frames
        self.assertIn('data-parallax-axis="y"', html)
        self.assertIn('data-parallax-axis="x"', html)
        self.assertEqual(len(resp.context['facilities_showcase_images']), 6)


class PerformanceOptimizationTestCase(TestCase):
    """Verify automatic WebP resizing on upload and homepage context caching."""

    @classmethod
    def setUpClass(cls):
        import shutil
        import tempfile
        from django.test import override_settings

        super().setUpClass()
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()

        def _cleanup():
            cls._media_override.disable()
            shutil.rmtree(cls._temp_media, ignore_errors=True)

        cls.addClassCleanup(_cleanup)

    def test_large_uploaded_image_is_resized_and_converted_to_webp(self):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from content.models import GalleryImage

        buf = BytesIO()
        Image.new('RGB', (2400, 1800), color='teal').save(buf, 'jpeg')
        buf.seek(0)
        upload = SimpleUploadedFile('large_photo.jpg', buf.read(), content_type='image/jpeg')

        item = GalleryImage.objects.create(title='Large Photo', media_type='image', image=upload)
        self.assertTrue(item.image.name.endswith('.webp'))
        self.assertEqual(item.image_width, 1600)
        self.assertEqual(item.image_height, 1200)

    def test_home_public_context_cache_and_invalidation(self):
        from django.core.cache import cache
        from django.test import override_settings
        from content.models import RoomType
        from content.views import HOME_CONTEXT_CACHE_KEY

        with override_settings(CACHES={
            'default': {
                'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
                'LOCATION': 'perf-test-cache-method',
            }
        }):
            # First request may lazily initialize singleton info rows via get_or_create
            resp1 = self.client.get('/')
            self.assertEqual(resp1.status_code, 200)

            cache.delete(HOME_CONTEXT_CACHE_KEY)
            resp2 = self.client.get('/')
            self.assertEqual(resp2.status_code, 200)
            self.assertIsNotNone(cache.get(HOME_CONTEXT_CACHE_KEY))

            # Saving a RoomType should invalidate the cached context
            RoomType.objects.create(
                name='Cached Suite',
                slug='cached-suite',
                base_price_per_night=6000,
                short_description='Cache test room',
            )
            self.assertIsNone(cache.get(HOME_CONTEXT_CACHE_KEY))





