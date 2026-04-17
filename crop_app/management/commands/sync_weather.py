from django.core.management.base import BaseCommand
from crop_app.models import District, ClimatePrediction
import requests
import random

class Command(BaseCommand):
    help = 'Syncs real-time climate data for districts'

    def handle(self, *args, **options):
        districts = District.objects.all()
        if not districts:
            self.stdout.write(self.style.WARNING("No districts found. Run seed_data first."))
            return

        for district in districts:
            # In a real app, you'd use a real API key and requests
            # API_KEY = 'your_key'
            # url = f'http://api.openweathermap.org/data/2.5/weather?q={district.name},RW&appid={API_KEY}&units=metric'
            # For now, we simulate real-time updates as requested
            
            temp = random.uniform(15, 30)
            rainfall = random.uniform(50, 200)
            
            ClimatePrediction.objects.update_or_create(
                district=district,
                season='Current Season',
                defaults={
                    'predicted_temp': temp,
                    'predicted_rainfall': rainfall
                }
            )
            self.stdout.write(self.style.SUCCESS(f"Synced {district.name}: {temp:.1f}°C"))
