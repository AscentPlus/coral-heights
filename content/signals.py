"""Signal handlers to delete unused image files when content models change."""

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from hotel_info.models import HotelInfo, NearbyPlace, RestaurantInfo

from .models import Attraction, ContactInformation, Facility, GalleryImage, Room, RoomType
from .views import HOME_CONTEXT_CACHE_KEY


def _delete_unused_file(model_class, field_name, file_field, exclude_pk=None):
    """Delete a media file from storage if no other model row references it."""
    if not file_field or not file_field.name:
        return

    qs = model_class.objects.filter(**{field_name: file_field.name})
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        return

    storage = file_field.storage
    if storage.exists(file_field.name):
        storage.delete(file_field.name)


@receiver(pre_save, sender=RoomType)
@receiver(pre_save, sender=Facility)
@receiver(pre_save, sender=Attraction)
@receiver(pre_save, sender=GalleryImage)
@receiver(pre_save, sender=NearbyPlace)
def delete_replaced_image_on_save(sender, instance, **kwargs):
    """Remove previous media files when a model's image or video is replaced or cleared."""
    if not instance.pk:
        return

    fields = ['image', 'video'] if sender is GalleryImage else ['image']
    try:
        previous = sender.objects.only(*fields).get(pk=instance.pk)
    except sender.DoesNotExist:
        return

    for field_name in fields:
        old_file = getattr(previous, field_name)
        new_file = getattr(instance, field_name)
        new_name = new_file.name if new_file else ''
        if old_file and old_file.name and old_file.name != new_name:
            _delete_unused_file(sender, field_name, old_file, exclude_pk=instance.pk)


@receiver(post_delete, sender=RoomType)
@receiver(post_delete, sender=Facility)
@receiver(post_delete, sender=Attraction)
@receiver(post_delete, sender=GalleryImage)
@receiver(post_delete, sender=NearbyPlace)
def delete_image_on_delete(sender, instance, **kwargs):
    """Remove media files from storage when a model instance is deleted."""
    fields = ['image', 'video'] if sender is GalleryImage else ['image']
    for field_name in fields:
        file_field = getattr(instance, field_name)
        if file_field:
            _delete_unused_file(sender, field_name, file_field)


@receiver(post_save, sender=RoomType)
@receiver(post_save, sender=Room)
@receiver(post_save, sender=Facility)
@receiver(post_save, sender=Attraction)
@receiver(post_save, sender=GalleryImage)
@receiver(post_save, sender=ContactInformation)
@receiver(post_save, sender=NearbyPlace)
@receiver(post_save, sender=HotelInfo)
@receiver(post_save, sender=RestaurantInfo)
@receiver(post_delete, sender=RoomType)
@receiver(post_delete, sender=Room)
@receiver(post_delete, sender=Facility)
@receiver(post_delete, sender=Attraction)
@receiver(post_delete, sender=GalleryImage)
@receiver(post_delete, sender=ContactInformation)
@receiver(post_delete, sender=NearbyPlace)
@receiver(post_delete, sender=HotelInfo)
@receiver(post_delete, sender=RestaurantInfo)
def invalidate_home_public_context_cache(sender, **kwargs):
    """Clear cached homepage context whenever public content changes."""
    try:
        cache.delete(HOME_CONTEXT_CACHE_KEY)
    except Exception:
        pass

