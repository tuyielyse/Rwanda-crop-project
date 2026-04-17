from django.db import models
from django.contrib.auth.models import User

class District(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Crop(models.Model):
    name = models.CharField(max_length=100)
    min_temp = models.DecimalField(max_digits=5, decimal_places=2)
    max_temp = models.DecimalField(max_digits=5, decimal_places=2)
    min_rainfall = models.DecimalField(max_digits=7, decimal_places=2)
    max_rainfall = models.DecimalField(max_digits=7, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class ClimatePrediction(models.Model):
    district = models.ForeignKey(District, on_delete=models.CASCADE)
    season = models.CharField(max_length=50)
    predicted_temp = models.DecimalField(max_digits=5, decimal_places=2)
    predicted_rainfall = models.DecimalField(max_digits=7, decimal_places=2)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.district.name} - {self.season}"

class SavedRecommendation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    district = models.ForeignKey(District, on_delete=models.CASCADE)
    season = models.CharField(max_length=50)
    recommendation_summary = models.TextField()
    adapt_score = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s report: {self.district.name} ({self.season})"

class FarmerProfile(models.Model):
    ROLE_CHOICES = (
        ('FARMER', 'Farmer'),
        ('LEADER', 'Agricultural Leader'),
        ('ADMIN', 'System Administrator'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    location = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='FARMER')
    is_approved = models.BooleanField(default=False)
    setup_complete = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username}'s Profile ({self.get_role_display()})"

class FarmerCrop(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cultivated_crops')
    crop = models.ForeignKey(Crop, on_delete=models.CASCADE)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'crop')

    def __str__(self):
        return f"{self.user.username} cultivates {self.crop.name}"
