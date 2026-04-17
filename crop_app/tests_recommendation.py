from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import District, Crop, FarmerProfile, FarmerCrop, ClimatePrediction

class RecommendationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.district = District.objects.create(name="Musanze")
        self.crop1 = Crop.objects.create(
            name="Maize", min_temp=15, max_temp=25, min_rainfall=400, max_rainfall=800
        )
        self.crop2 = Crop.objects.create(
            name="Coffee", min_temp=18, max_temp=22, min_rainfall=1000, max_rainfall=1500
        )
        self.user = User.objects.create_user(username='farmer1', password='password')
        self.profile = FarmerProfile.objects.create(user=self.user, location=self.district, setup_complete=True, is_approved=True)
        FarmerCrop.objects.create(user=self.user, crop=self.crop1)
        
        # Prediction for Season A
        ClimatePrediction.objects.create(
            district=self.district, season='A', predicted_temp=20, predicted_rainfall=600
        )

    def test_recommend_general(self):
        self.client.login(username='farmer1', password='password')
        response = self.client.post('/recommend/', {'district': self.district.id, 'season': 'A'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('recommendations', response.context)
        # Maize should be recommended as it fits (20C, 600mm)
        maize_rec = next(r for r in response.context['recommendations'] if r['name'] == 'Maize')
        self.assertTrue(maize_rec['is_recommended'])
        # Coffee should not be recommended (Needs 1000mm rain)
        coffee_rec = next(r for r in response.context['recommendations'] if r['name'] == 'Coffee')
        self.assertFalse(coffee_rec['is_recommended'])

    def test_focused_analysis_default(self):
        """Test that a farmer's registered crops show up in focused analysis by default."""
        self.client.login(username='farmer1', password='password')
        response = self.client.post('/recommend/', {'district': self.district.id, 'season': 'A'})
        self.assertIn('focused_analysis', response.context)
        focused_names = [r['name'] for r in response.context['focused_analysis']]
        self.assertIn('Maize', focused_names)

    def test_focused_analysis_manual_selection(self):
        """Test that manually selected crops show up in focused analysis."""
        self.client.login(username='farmer1', password='password')
        response = self.client.post('/recommend/', {
            'district': self.district.id, 
            'season': 'A', 
            'selected_crops': [self.crop2.id] # Select Coffee manually
        })
        focused_names = [r['name'] for r in response.context['focused_analysis']]
        self.assertIn('Coffee', focused_names)
        self.assertNotIn('Maize', focused_names) # Manual selection overrides default

    def test_api_district_crops(self):
        """Test the AJAX endpoint for district-specific crops."""
        url = f'/api/district-crops/{self.district.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['district'], 'Musanze')
        # Maize is cultivated by farmer1 in Musanze
        self.assertTrue(any(c['name'] == 'Maize' for c in data['popular_crops']))
