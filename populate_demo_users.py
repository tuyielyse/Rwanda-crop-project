import os
import sys
import django
import random

# Add the current directory to sys.path
sys.path.append(os.getcwd())

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rwanda_crop_system.settings')
django.setup()

from django.contrib.auth.models import User
from crop_app.models import District, FarmerProfile, Crop, FarmerCrop

def create_demo_data():
    password = 'Rwanda@2026'
    
    # Ensure some districts exist
    district_names = ['Gasabo', 'Musanze', 'Rubavu', 'Nyaruguru', 'Kayonza']
    districts = []
    for name in district_names:
        d, _ = District.objects.get_or_create(name=name)
        districts.append(d)
    
    # Ensure some crops exist
    crop_data = [
        ('Maize', 18, 30, 500, 1200),
        ('Beans', 15, 25, 300, 600),
        ('Irish Potato', 12, 20, 600, 1000),
        ('Cassava', 20, 35, 1000, 2000),
        ('Rice', 20, 35, 1200, 1800),
        ('Coffee', 18, 24, 1500, 2200),
        ('Tea', 15, 20, 1500, 2500),
        ('Wheat', 15, 25, 400, 800),
        ('Sorghum', 20, 32, 400, 900),
        ('Bananas', 22, 30, 1200, 2400)
    ]
    crops = []
    for name, min_t, max_t, min_r, max_r in crop_data:
        c, _ = Crop.objects.get_or_create(
            name=name,
            defaults={
                'min_temp': min_t,
                'max_temp': max_t,
                'min_rainfall': min_r,
                'max_rainfall': max_r
            }
        )
        crops.append(c)

    # Demo User Specs
    users_to_create = [
        ('admin_eric', 'ADMIN', None),
        ('leader_marie', 'LEADER', 'Musanze'),
        ('leader_john', 'LEADER', 'Gasabo'),
        ('farmer_jean', 'FARMER', 'Gasabo'),
        ('farmer_claudine', 'FARMER', 'Musanze'),
        ('farmer_patrick', 'FARMER', 'Rubavu'),
        ('farmer_beatrice', 'FARMER', 'Kayonza'),
        ('farmer_gabriel', 'FARMER', 'Nyaruguru')
    ]

    print("Creating demo users...")
    for username, role, d_name in users_to_create:
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(username=username, password=password)
            
            # Link district
            district = District.objects.filter(name=d_name).first() if d_name else None
            
            # Create/Update profile
            profile, _ = FarmerProfile.objects.get_or_create(user=user)
            profile.role = role
            profile.location = district
            profile.setup_complete = True
            profile.save()
            
            # Assign random crops to farmers
            if role == 'FARMER':
                assigned_crops = random.sample(crops, k=random.randint(2, 4))
                for c in assigned_crops:
                    FarmerCrop.objects.get_or_create(user=user, crop=c)
            
            print(f"Created {role}: {username}")
        else:
            # Ensure existing users have the correct role and setup
            user = User.objects.get(username=username)
            profile, _ = FarmerProfile.objects.get_or_create(user=user)
            profile.role = role
            profile.setup_complete = True
            profile.save()
            print(f"Updated existing user {username} with role {role}")

if __name__ == "__main__":
    create_demo_data()
    print("\nPopulation complete!")
