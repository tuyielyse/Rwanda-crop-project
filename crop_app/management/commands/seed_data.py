from django.core.management.base import BaseCommand
from crop_app.models import District, Crop

class Command(BaseCommand):
    help = 'Seeds initial data for districts and crops'

    def handle(self, *args, **options):
        districts = [
            'Nyarugenge', 'Gasabo', 'Kicukiro', 'Musanze', 'Burera', 
            'Gakenke', 'Gicumbi', 'Rulindo', 'Nyagatare', 'Gatsibo', 
            'Kayonza', 'Kirehe', 'Ngoma', 'Rwamagana', 'Bugesera',
            'Muhanga', 'Kamonyi', 'Ruhango', 'Nyanza', 'Huye', 
            'Nyaruguru', 'Gisagara', 'Nyamagabe', 'Rubavu', 'Nyabihu', 
            'Ngororero', 'Karongi', 'Rutsiro', 'Nyamasheke', 'Rusizi'
        ]
        
        for name in districts:
            District.objects.get_or_create(name=name)
            
        crops = [
            {'name': 'Maize', 'min_temp': 15, 'max_temp': 30, 'min_rainfall': 500, 'max_rainfall': 1500},
            {'name': 'Beans', 'min_temp': 12, 'max_temp': 28, 'min_rainfall': 300, 'max_rainfall': 800},
            {'name': 'Irish Potatoes', 'min_temp': 10, 'max_temp': 20, 'min_rainfall': 600, 'max_rainfall': 1200},
            {'name': 'Sorghum', 'min_temp': 20, 'max_temp': 35, 'min_rainfall': 400, 'max_rainfall': 1000},
            {'name': 'Coffee', 'min_temp': 15, 'max_temp': 24, 'min_rainfall': 1200, 'max_rainfall': 2200},
        ]
        
        for c in crops:
            Crop.objects.get_or_create(**c)
            
        self.stdout.write(self.style.SUCCESS("Successfully seeded 30 districts and 5 core crops!"))
