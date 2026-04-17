import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rwanda_crop_system.settings')
django.setup()

from crop_app.models import Crop

def expand_crops():
    print("Expanding crop database...")
    
    # List of 22 crops with realistic requirements for Rwanda
    crops_data = [
        ("Maize", 18.0, 32.0, 500, 800),
        ("Irish Potatoes", 15.0, 20.0, 600, 1200),
        ("Beans", 15.0, 27.0, 300, 500),
        ("Cassava", 25.0, 32.0, 1000, 1500),
        ("Sweet Potatoes", 15.0, 30.0, 750, 1000),
        ("Rice", 20.0, 35.0, 1000, 1500),
        ("Sorghum", 20.0, 35.0, 400, 750),
        ("Wheat", 15.0, 23.0, 600, 900),
        ("Coffee (Arabica)", 18.0, 22.0, 1200, 1800),
        ("Tea", 13.0, 30.0, 1500, 2500),
        ("Bananas", 20.0, 30.0, 1200, 2200),
        ("Soybeans", 20.0, 30.0, 450, 700),
        ("Groundnuts", 20.0, 30.0, 500, 1000),
        ("Pineapples", 20.0, 30.0, 1000, 1500),
        ("Passion Fruit", 18.0, 28.0, 900, 1200),
        ("Vegetables (Cabbage)", 15.0, 20.0, 500, 1000),
        ("Tomatoes", 18.0, 27.0, 400, 600),
        ("Onions", 15.0, 25.0, 350, 600),
        ("Garlic", 12.0, 24.0, 400, 800),
        ("Sunflowers", 20.0, 25.0, 500, 750),
        ("Pyrethrum", 10.0, 20.0, 1000, 1200),
        ("Macadamia", 20.0, 25.0, 1200, 2000)
    ]
    
    count = 0
    for name, min_t, max_t, min_r, max_r in crops_data:
        crop, created = Crop.objects.get_or_create(
            name=name,
            defaults={
                'min_temp': min_t,
                'max_temp': max_t,
                'min_rainfall': min_r,
                'max_rainfall': max_r
            }
        )
        if created:
            count += 1
            print(f"Added crop: {name}")
        else:
            # Update existing to match new data
            crop.min_temp = min_t
            crop.max_temp = max_t
            crop.min_rainfall = min_r
            crop.max_rainfall = max_r
            crop.save()
            print(f"Updated crop: {name}")

    print(f"Expansion complete! Total new crops added: {count}. Total crops in DB: {Crop.objects.count()}")

if __name__ == "__main__":
    expand_crops()
