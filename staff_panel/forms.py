from django import forms
from django.contrib.auth.models import User
from .models import StaffProfile


class StaffLoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20 text-sm'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20 text-sm'
        })
    )


class StaffCreateForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'New staff username',
            'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Temporary password',
            'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20'
        })
    )
    access_bookings = forms.BooleanField(
        required=False,
        initial=True,
        label="Bookings & Enquiries",
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-teal-800 rounded border-slate-300 focus:ring-teal-700'
        })
    )
    access_website = forms.BooleanField(
        required=False,
        initial=False,
        label="Website Management",
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-teal-800 rounded border-slate-300 focus:ring-teal-700'
        })
    )

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "A user with this username already exists.")
        return username

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password:
            from django.contrib.auth.password_validation import validate_password
            username = self.cleaned_data.get('username')
            validate_password(password, user=User(username=username))
        return password

    def clean(self):
        cleaned_data = super().clean()
        bookings = cleaned_data.get('access_bookings')
        website = cleaned_data.get('access_website')

        if not bookings and not website:
            raise forms.ValidationError(
                "Select at least one section for staff access permissions.")

        if bookings and website:
            cleaned_data['access_level'] = StaffProfile.ACCESS_BOTH
        elif website:
            cleaned_data['access_level'] = StaffProfile.ACCESS_WEBSITE
        else:
            cleaned_data['access_level'] = StaffProfile.ACCESS_BOOKINGS

        return cleaned_data

    def save(self):
        username = self.cleaned_data['username']
        password = self.cleaned_data['password']
        access_level = self.cleaned_data['access_level']

        user = User.objects.create_user(
            username=username,
            password=password,
            is_staff=False,
            is_superuser=False,
            is_active=True
        )

        StaffProfile.objects.create(
            user=user,
            access_level=access_level
        )

        return user


# --- Website Content Management Forms ---
from django.utils.text import slugify
from content.models import RoomType, Facility, Attraction, ContactInformation, GalleryImage, HOME_GALLERY_MAX
from content.video_utils import detect_video_orientation

input_style = "w-full px-3.5 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20 bg-white"
textarea_style = "w-full px-3.5 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700/20 bg-white"
file_style = "w-full text-xs text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-teal-50 file:text-teal-900 hover:file:bg-teal-100"


class RoomTypeForm(forms.ModelForm):
    class Meta:
        model = RoomType
        fields = [
            'name', 'short_description', 'long_description',
            'base_price_per_night', 'max_occupancy', 'bed_type',
            'image', 'image_url', 'display_order'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': input_style}),
            'short_description': forms.Textarea(attrs={'class': textarea_style, 'rows': 2}),
            'long_description': forms.Textarea(attrs={'class': textarea_style, 'rows': 4}),
            'base_price_per_night': forms.NumberInput(attrs={'class': input_style, 'step': '0.01'}),
            'max_occupancy': forms.NumberInput(attrs={'class': input_style, 'min': '1'}),
            'bed_type': forms.TextInput(attrs={'class': input_style}),
            'image': forms.FileInput(attrs={'class': file_style}),
            'image_url': forms.TextInput(attrs={'class': input_style}),
            'display_order': forms.NumberInput(attrs={'class': input_style}),
        }

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            base_slug = slugify(instance.name) or 'room'
            slug = base_slug
            counter = 2
            qs = RoomType.objects.all()
            if instance.pk:
                qs = qs.exclude(pk=instance.pk)
            while qs.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            instance.slug = slug
        if commit:
            instance.save()
        return instance


class FacilityForm(forms.ModelForm):
    class Meta:
        model = Facility
        fields = ['name', 'description', 'image', 'display_order']
        widgets = {
            'name': forms.TextInput(attrs={'class': input_style}),
            'description': forms.TextInput(attrs={
                'class': input_style,
                'placeholder': 'Short 1-line description (e.g. Keyless digital entry with 24/7 monitoring)',
            }),
            'image': forms.FileInput(attrs={'class': file_style, 'accept': 'image/*'}),
            'display_order': forms.NumberInput(attrs={'class': input_style}),
        }


class AttractionForm(forms.ModelForm):
    class Meta:
        model = Attraction
        fields = ['name', 'description', 'distance_label', 'image', 'image_url', 'display_order']
        widgets = {
            'name': forms.TextInput(attrs={'class': input_style}),
            'description': forms.Textarea(attrs={'class': textarea_style, 'rows': 3}),
            'distance_label': forms.TextInput(attrs={'class': input_style}),
            'image': forms.FileInput(attrs={'class': file_style}),
            'image_url': forms.TextInput(attrs={'class': input_style}),
            'display_order': forms.NumberInput(attrs={'class': input_style}),
        }


class ContactInformationForm(forms.ModelForm):
    class Meta:
        model = ContactInformation
        fields = [
            'primary_phone', 'landline_1', 'landline_2', 'whatsapp_number',
            'email', 'facebook_url', 'instagram_url', 'youtube_url',
            'address_line_1', 'address_line_2', 'address_line_3'
        ]
        widgets = {
            'primary_phone': forms.TextInput(attrs={'class': input_style}),
            'landline_1': forms.TextInput(attrs={'class': input_style}),
            'landline_2': forms.TextInput(attrs={'class': input_style}),
            'whatsapp_number': forms.TextInput(attrs={'class': input_style}),
            'email': forms.EmailInput(attrs={'class': input_style}),
            'facebook_url': forms.URLInput(attrs={'class': input_style}),
            'instagram_url': forms.URLInput(attrs={'class': input_style}),
            'youtube_url': forms.URLInput(attrs={'class': input_style}),
            'address_line_1': forms.TextInput(attrs={'class': input_style}),
            'address_line_2': forms.TextInput(attrs={'class': input_style}),
            'address_line_3': forms.TextInput(attrs={'class': input_style}),
        }


class GalleryImageForm(forms.ModelForm):
    class Meta:
        model = GalleryImage
        fields = [
            'title', 'media_type', 'image', 'video',
            'video_orientation', 'show_on_home', 'display_order',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': input_style,
            }),
            'media_type': forms.Select(attrs={
                'class': input_style,
                'x-model': 'mediaType',
                '@change': 'onMediaTypeChange',
            }),
            'image': forms.FileInput(attrs={
                'class': file_style,
                'accept': 'image/*',
            }),
            'video': forms.FileInput(attrs={
                'class': file_style,
                'accept': 'video/mp4,video/webm,.mp4,.webm',
                '@change': 'onVideoFileChange',
            }),
            'video_orientation': forms.HiddenInput(attrs={
                ':value': 'videoOrientation',
            }),
            'show_on_home': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-teal-800 rounded border-slate-300 focus:ring-teal-700',
            }),
            'display_order': forms.NumberInput(attrs={'class': input_style}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['video_orientation'].required = False
        self.fields['media_type'].choices = [
            ('', 'Select media type...'),
            ('image', 'Image'),
            ('video', 'Video'),
        ]
        if not (self.instance and self.instance.pk) and not self.is_bound:
            self.initial['media_type'] = ''

    def clean(self):
        cleaned_data = super().clean()
        media_type = cleaned_data.get('media_type')
        if not cleaned_data.get('video_orientation'):
            cleaned_data['video_orientation'] = 'landscape'
        image = cleaned_data.get('image')
        video = cleaned_data.get('video')

        has_existing_image = bool(self.instance and self.instance.pk and self.instance.image)
        has_existing_video = bool(self.instance and self.instance.pk and self.instance.video)

        if media_type == 'image' and not image and not has_existing_image:
            self.add_error('image', "No image file was received. Please choose an image file.")
        elif media_type == 'video' and not video and not has_existing_video:
            self.add_error('video', "No video file was received. Please choose an MP4 or WebM file.")

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.media_type == 'video':
            instance.image = None
            video_file = self.cleaned_data.get('video') or instance.video
            detected = detect_video_orientation(video_file)
            if detected:
                instance.video_orientation = detected
        else:
            instance.video = None
        if commit:
            instance.save()
        return instance

    def clean_show_on_home(self):
        show_on_home = self.cleaned_data.get('show_on_home')
        if show_on_home:
            qs = GalleryImage.objects.filter(show_on_home=True)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.count() >= HOME_GALLERY_MAX:
                raise forms.ValidationError(
                    f"Maximum {HOME_GALLERY_MAX} items can be featured on the homepage. Uncheck another item first."
                )
        return show_on_home

