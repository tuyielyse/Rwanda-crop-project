import os
import django
import random

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rwanda_crop_system.settings')
django.setup()

from django.contrib.auth.models import User
from crop_app.models import District, Crop, FarmerProfile, FarmerCrop

def populate():
    print("Starting population script...")
    
    # Sample names for farmers
    names = [
        "Musa Kamanzi", "Divine Uwera", "Jean Bosco", "Alice Mutoni", 
        "Emmanuel Gatete", "Sifa Gasana", "Patrick Rusagara", "Grace Umutoni",
        "Olivier Bigirimana", "Sandrine Ingabire", "Fabrice Habimana", "Rose Mukamana"
    ]
    
    districts = list(District.objects.all())
    crops = list(Crop.objects.all())
    
    if not districts or not crops:
        print("Error: Districts or Crops not found. Please ensure they exist first.")
        return

    for name in names:
        username = name.lower().replace(" ", "_")
        email = f"{username}@example.com"
        
        # Create user
        user, created = User.objects.get_or_create(username=username, defaults={'email': email})
        if created:
            user.set_password('farmer123')
            user.save()
            print(f"Created user: {username}")
        else:
            print(f"User {username} already exists")

        # Create/Update profile
        profile, _ = FarmerProfile.objects.get_or_create(user=user)
        profile.location = random.choice(districts)
        profile.setup_complete = True
        profile.save()
        
        # Assign random crops (2-4 per farmer)
        farmer_crops = random.sample(crops, random.randint(2, 4))
        for crop in farmer_crops:
            FarmerCrop.objects.get_or_create(user=user, crop=crop)
            
    print("Population complete! 12 sample farmers added/updated.")

if __name__ == "__main__":
    populate()
