from django.core.management.base import BaseCommand

from content.image_utils import optimize_uploaded_image
from content.models import Attraction, Facility, GalleryImage, RoomType


class Command(BaseCommand):
    help = "Resize and convert existing uploaded media images to optimized WebP."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show which images would be optimized without modifying them.',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-optimize images even if they are already in .webp format.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']
        targets = [
            (RoomType.objects.exclude(image='').exclude(image__isnull=True), 1400),
            (Facility.objects.exclude(image='').exclude(image__isnull=True), 1200),
            (Attraction.objects.exclude(image='').exclude(image__isnull=True), 1200),
            (
                GalleryImage.objects.filter(media_type='image')
                .exclude(image='')
                .exclude(image__isnull=True),
                1600,
            ),
        ]

        optimized_count = 0
        skipped_count = 0

        for queryset, max_dim in targets:
            for obj in queryset.iterator():
                old_name = obj.image.name
                if not old_name:
                    continue
                if not force and old_name.lower().endswith('.webp'):
                    skipped_count += 1
                    continue

                if dry_run:
                    self.stdout.write(f"[DRY RUN] Would optimize {obj.__class__.__name__} #{obj.pk}: {old_name}")
                    optimized_count += 1
                    continue

                storage = obj.image.storage
                if optimize_uploaded_image(obj.image, max_dimension=max_dim, force=True):
                    obj.save()
                    if old_name != obj.image.name:
                        try:
                            storage.delete(old_name)
                        except Exception:
                            pass
                    optimized_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f"Optimized {obj.__class__.__name__} #{obj.pk}: {old_name} -> {obj.image.name}")
                    )
                else:
                    skipped_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Done. Optimized: {optimized_count}, Skipped: {skipped_count}.")
        )

