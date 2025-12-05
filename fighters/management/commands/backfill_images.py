import requests
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from fighters.models import Fighter
import time

class Command(BaseCommand):
    help = 'Backfill missing fighter images from their UFC profile URLs'

    def handle(self, *args, **options):
        fighters = Fighter.objects.filter(image_url__isnull=True) | Fighter.objects.filter(image_url='')
        total = fighters.count()
        self.stdout.write(f"Found {total} fighters with missing images.")

        for i, fighter in enumerate(fighters):
            url = fighter.url
            if not url:
                # Construct fallback URL
                slug = f"{fighter.first_name}-{fighter.last_name}".lower().replace(' ', '-')
                url = f"https://www.ufc.com/athlete/{slug}"
                self.stdout.write(f"Constructed fallback URL: {url}")
            
            try:
                if not url.startswith('http'):
                    url = f"https://www.ufc.com{url}"

                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                res = requests.get(url, headers=headers, timeout=10)
                
                if res.status_code != 200:
                    self.stdout.write(self.style.ERROR(f"Failed to fetch {url}: Status {res.status_code}"))
                    continue

                soup = BeautifulSoup(res.content, 'html.parser')
                
                # Try to find the image
                # Common classes for fighter images on UFC.com
                image_tag = soup.find('img', class_='hero-profile__image')
                
                if not image_tag:
                    # Try alternative classes or structures if the main one fails
                    image_tag = soup.find('img', class_='c-bio__image')

                if image_tag and image_tag.get('src'):
                    image_url = image_tag['src']
                    fighter.image_url = image_url
                    fighter.save()
                    self.stdout.write(self.style.SUCCESS(f"Updated image for {fighter.full_name}: {image_url}"))
                else:
                    self.stdout.write(self.style.WARNING(f"No image found for {fighter.full_name}"))
                
                # Be nice to the server
                time.sleep(1)

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing {fighter.full_name}: {e}"))
