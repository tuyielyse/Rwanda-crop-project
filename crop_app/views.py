from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import District, Crop, ClimatePrediction, SavedRecommendation, FarmerProfile, FarmerCrop
from django.db.models import Count
import requests
import os
import json
import csv
import random
from django.http import HttpResponse

def ensure_prediction(district, season):
    """Helper to ensure climate data exists for a district/season."""
    if not district:
        return None
    prediction = ClimatePrediction.objects.filter(district=district, season=season).first()
    if not prediction:
        # Generate realistic default data for Rwanda
        # Seasons: A (wet/cool), B (heavily wet), C (dry/hot)
        if season == 'A':
            temp = random.uniform(18.0, 24.0)
            rain = random.uniform(400.0, 700.0)
        elif season == 'B':
            temp = random.uniform(17.0, 22.0)
            rain = random.uniform(800.0, 1500.0)
        else: # Season C
            temp = random.uniform(22.0, 28.0)
            rain = random.uniform(50.0, 300.0)
            
        prediction = ClimatePrediction.objects.create(
            district=district,
            season=season,
            predicted_temp=round(temp, 1),
            predicted_rainfall=round(rain, 1)
        )
    return prediction

def get_adaptation_tips(prediction):
    tips = []
    if prediction.predicted_rainfall < 200:
        tips.append({"title": "Drought Resilience", "text": "Predicted rainfall is low for this season. Focus on water retention.", "icon": "bi-sun"})
    elif prediction.predicted_rainfall < 500:
        tips.append({"title": "Soil Moisture", "text": "Moderate rainfall. Use mulching to preserve moisture.", "icon": "bi-moisture"})
    else:
        tips.append({"title": "Erosion Control", "text": "High rainfall. Terracing is recommended.", "icon": "bi-water"})
        
    if prediction.predicted_temp > 25:
        tips.append({"title": "Heat Shielding", "text": "Warm temperatures. Provide shade for sensitive crops.", "icon": "bi-thermometer-high"})
    return tips

@login_required
def dashboard(request):
    # Ensure profile exists
    profile, created = FarmerProfile.objects.get_or_create(user=request.user)
    
    if not profile.setup_complete:
        return redirect('farm_setup')
        
    if not profile.is_approved:
        return redirect('pending_approval')
        
    farmer_district = profile.location
    farmer_crops = FarmerCrop.objects.filter(user=request.user).select_related('crop')
    
    total_districts = District.objects.count()
    total_crops = Crop.objects.count()
    
    # Farmer specific prediction - Ensure it exists if district is set
    prediction = ensure_prediction(farmer_district, 'A') if farmer_district else None
    
    # Personalized advice
    personalized_alerts = []
    if prediction:
        for f_crop in farmer_crops:
            crop = f_crop.crop
            risk = False
            message = ""
            
            if prediction.predicted_temp > crop.max_temp:
                risk = True
                message = f"Temperature alert! Predicted {prediction.predicted_temp}°C exceeds {crop.name}'s max limit of {crop.max_temp}°C."
            elif prediction.predicted_temp < crop.min_temp:
                risk = True
                message = f"Cold alert! Predicted {prediction.predicted_temp}°C is below {crop.name}'s min requirement of {crop.min_temp}°C."
                
            if prediction.predicted_rainfall < crop.min_rainfall:
                risk = True
                message += f" Drought risk! Predicted rainfall ({prediction.predicted_rainfall}mm) is too low for {crop.name}."
            
            if risk:
                personalized_alerts.append({
                    'crop': crop.name,
                    'message': message,
                    'type': 'danger'
                })
            else:
                personalized_alerts.append({
                    'crop': crop.name,
                    'message': f"Climate conditions for {crop.name} in {farmer_district.name} look optimal for the next season!",
                    'type': 'success'
                })

    latest_predictions = ClimatePrediction.objects.select_related('district').order_by('-updated_at')[:5]
    
    context = {
        'profile': profile,
        'role': profile.role,
        'farmer_crops': farmer_crops,
        'personalized_alerts': personalized_alerts,
        'total_districts': total_districts,
        'total_crops': total_crops,
        'latest_predictions': latest_predictions,
    }
    return render(request, 'crop_app/dashboard.html', context)

@login_required
def crop_list(request):
    if request.user.profile.role == 'FARMER':
        return redirect('dashboard')
    crops = Crop.objects.all()
    return render(request, 'crop_app/crop_list.html', {'crops': crops})

@login_required
def crop_detail(request, pk):
    if request.user.profile.role == 'FARMER':
        return redirect('dashboard')
    crop = get_object_or_404(Crop, pk=pk)
    return render(request, 'crop_app/crop_form.html', {'crop': crop})

@login_required
def recommend(request):
    districts = District.objects.all()
    # Get available seasons
    seasons = ['A', 'B', 'C']
    
    recommendations = None
    focused_analysis = []
    selected_district = None
    selected_season = None
    prediction = None
    avg_adapt_score = 0
    adaptation_tips = []
    trend_labels = []
    trend_temp = []
    trend_rain = []
    
    all_crops = Crop.objects.all()
    
    if request.method == 'POST':
        district_id = request.POST.get('district')
        season_name = request.POST.get('season')
        selected_crop_ids = request.POST.getlist('selected_crops')
        
        selected_district = get_object_or_404(District, pk=district_id)
        selected_season = season_name
        
        if selected_district and selected_season:
            # Guarantee data exists
            prediction = ensure_prediction(selected_district, selected_season)
            
            # Calculate for all crops for general recommendations
            recommendations = []
            total_adapt_score = 0
            
            # Helper for adaptability calculation
            def calc_adapt(crop, pred):
                t_range = float(crop.max_temp - crop.min_temp)
                r_range = float(crop.max_rainfall - crop.min_rainfall)
                t_mid = float(crop.min_temp + crop.max_temp) / 2
                r_mid = float(crop.min_rainfall + crop.max_rainfall) / 2
                t_diff = abs(float(pred.predicted_temp) - t_mid)
                r_diff = abs(float(pred.predicted_rainfall) - r_mid)
                t_s = 100 - (t_diff / (t_range/2 if t_range else 1) * 50)
                r_s = 100 - (r_diff / (r_range/2 if r_range else 1) * 50)
                return max(5, min(100, (t_s + r_s) / 2))

            for crop in all_crops:
                adapt_score = calc_adapt(crop, prediction)
                is_ok = (crop.min_temp <= prediction.predicted_temp <= crop.max_temp) and \
                        (crop.min_rainfall <= prediction.predicted_rainfall <= crop.max_rainfall)
                
                crop_data = {
                    'id': crop.id,
                    'name': crop.name,
                    'min_temp': crop.min_temp,
                    'max_temp': crop.max_temp,
                    'min_rainfall': crop.min_rainfall,
                    'max_rainfall': crop.max_rainfall,
                    'adapt_score': round(adapt_score),
                    'is_recommended': is_ok,
                    'is_min_risk': False
                }
                recommendations.append(crop_data)
                
                # Check if this crop was specifically requested or is a farmer's crop
                if str(crop.id) in selected_crop_ids:
                    focused_analysis.append(crop_data)
                
                total_adapt_score += adapt_score

            # Default to farmer's registered crops if no specific crops selected and user is farmer
            if not selected_crop_ids and request.user.is_authenticated:
                try:
                    farmer_crops = FarmerCrop.objects.filter(user=request.user).values_list('crop_id', flat=True)
                    if farmer_crops:
                        focused_analysis = [r for r in recommendations if r['id'] in farmer_crops]
                except:
                    pass

            # Sort and mark Top 2 for general
            recommendations.sort(key=lambda x: x['adapt_score'], reverse=True)
            for i in range(min(2, len(recommendations))):
                recommendations[i]['is_min_risk'] = True
            
            avg_adapt_score = round(total_adapt_score / len(recommendations)) if recommendations else 0
            adaptation_tips = get_adaptation_tips(prediction)
            
            # Trends for chart
            trends = ClimatePrediction.objects.filter(district=selected_district).order_by('season')
            trend_labels = [t.season for t in trends]
            trend_temp = [float(t.predicted_temp) for t in trends]
            trend_rain = [float(t.predicted_rainfall) for t in trends]

    context = {
        'districts': districts,
        'seasons': seasons,
        'all_app_crops': all_crops,
        'recommendations': recommendations,
        'focused_analysis': focused_analysis,
        'selected_district': selected_district,
        'selected_season': selected_season,
        'prediction': prediction,
        'avg_adapt_score': avg_adapt_score,
        'adaptation_tips': adaptation_tips,
        'seasonal_guide': [
            {'name': 'Season A (Umuhindo)', 'months': 'Sept - Feb', 'description': 'Main flowering/growth.', 'major_crops': 'Maize, Beans'},
            {'name': 'Season B (Umutamuruko)', 'months': 'Mar - Jun', 'description': 'Heavy rains.', 'major_crops': 'Potatoes, Vegetables'},
            {'name': 'Season C (Agasuka)', 'months': 'Jul - Aug', 'description': 'Short/dry period.', 'major_crops': 'Rice, Sweet Potatoes'}
        ],
        'trend_labels_json': json.dumps(trend_labels),
        'trend_temp_json': json.dumps(trend_temp),
        'trend_rain_json': json.dumps(trend_rain),
    }
    return render(request, 'crop_app/recommend.html', context)

@login_required
def save_recommendation(request):
    if request.method == 'POST':
        district_id = request.POST.get('district_id')
        season = request.POST.get('season')
        crops_text = request.POST.get('crops', 'No crops recommended')
        avg_score_raw = request.POST.get('score', '0')
        
        # Handle empty string for score
        try:
            avg_score = int(float(avg_score_raw))
        except (ValueError, TypeError):
            avg_score = 0
        
        district = get_object_or_404(District, pk=district_id)
        
        SavedRecommendation.objects.create(
            user=request.user,
            district=district,
            season=season,
            recommendation_summary=crops_text or "No crops recommended",
            adapt_score=avg_score
        )
        return redirect('saved_reports')
    return redirect('recommend')

@login_required
def saved_reports(request):
    reports = SavedRecommendation.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'crop_app/saved_reports.html', {'reports': reports})

@login_required
def export_recommendations_csv(request, district_id):
    district = get_object_or_404(District, pk=district_id)
    prediction = ClimatePrediction.objects.filter(district=district).first()
    
    crops = []
    if prediction:
        crops = Crop.objects.filter(
            min_temp__lte=prediction.predicted_temp,
            max_temp__gte=prediction.predicted_temp,
            min_rainfall__lte=prediction.predicted_rainfall,
            max_rainfall__gte=prediction.predicted_rainfall
        )
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="recommendations_{district.name}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Crop Name', 'Min Temp', 'Max Temp', 'Min Rainfall', 'Max Rainfall'])
    
    for crop in crops:
        writer.writerow([crop.name, crop.min_temp, crop.max_temp, crop.min_rainfall, crop.max_rainfall])
        
    return response

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        role = request.POST.get('role', 'FARMER')
        if form.is_valid():
            user = form.save()
            # Create profile
            profile = FarmerProfile.objects.create(user=user, role=role)
            
            # Auto-approve farmers, others need principal admin approval
            profile.is_approved = (role == 'FARMER')
            profile.save()
            
            login(request, user)
            if profile.is_approved:
                # If approved (e.g., FARMER), redirect to dashboard
                # The dashboard view will handle redirection to farm_setup if setup_complete is False
                return redirect('dashboard')
            else:
                # If not approved (e.g., ADMIN), redirect to pending approval
                return redirect('pending_approval')
    else:
        form = UserCreationForm()
    return render(request, 'crop_app/signup.html', {
        'form': form,
        'roles': FarmerProfile.ROLE_CHOICES
    })

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            # Check approval status after login
            profile = user.profile
            if profile.is_approved:
                return redirect('dashboard')
            else:
                # Redirect to a pending approval page or show a message
                return redirect('pending_approval') # Assuming 'pending_approval' URL exists
    else:
        form = AuthenticationForm()
    return render(request, 'crop_app/login.html', {'form': form})

def logout_view(request):
    if request.method == 'POST' or request.method == 'GET':
        logout(request)
        return redirect('login')

@login_required
def farm_setup(request):
    profile = get_object_or_404(FarmerProfile, user=request.user)
    districts = District.objects.all()
    all_crops = Crop.objects.all()
    farmer_crop_ids = FarmerCrop.objects.filter(user=request.user).values_list('crop_id', flat=True)
    
    if request.method == 'POST':
        district_id = request.POST.get('district')
        crop_ids = request.POST.getlist('crops')
        
        if district_id:
            profile.location = District.objects.get(pk=district_id)
            profile.setup_complete = True
            profile.save()
            
            # Update crops
            FarmerCrop.objects.filter(user=request.user).delete()
            for c_id in crop_ids:
                FarmerCrop.objects.create(user=request.user, crop_id=c_id)
                
            return redirect('dashboard')
            
    return render(request, 'crop_app/farm_setup.html', {
        'profile': profile,
        'districts': districts,
        'all_crops': all_crops,
        'farmer_crop_ids': list(farmer_crop_ids)
    })

@login_required
def farmer_list(request):
    search_query = request.GET.get('search', '')
    profiles = FarmerProfile.objects.filter(setup_complete=True).select_related('user', 'location').prefetch_related('user__cultivated_crops__crop')
    
    if search_query:
        profiles = profiles.filter(user__username__icontains=search_query) | profiles.filter(location__name__icontains=search_query)
        
    farmer_data = []
    for profile in profiles:
        farmer_crops = [fc.crop.name for fc in profile.user.cultivated_crops.all()]
        farmer_data.append({
            'username': profile.user.username,
            'display_name': profile.user.username.replace('_', ' '),
            'location': profile.location.name if profile.location else "Not set",
            'crops': farmer_crops,
            'crop_count': len(farmer_crops),
            'date_joined': profile.user.date_joined
        })
        
    return render(request, 'crop_app/farmer_list.html', {
        'farmers': farmer_data,
        'search_query': search_query
    })

@login_required
def pending_approval(request):
    return render(request, 'crop_app/pending_approval.html', {'profile': request.user.profile})

@login_required
def admin_approval_list(request):
    if not request.user.is_superuser:
        return redirect('dashboard')
    pending_users = FarmerProfile.objects.filter(is_approved=False).select_related('user', 'location')
    return render(request, 'crop_app/admin_approval_list.html', {'pending_users': pending_users})

@login_required
def approve_user(request, profile_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    profile = get_object_or_404(FarmerProfile, id=profile_id)
    profile.is_approved = True
    profile.save()
    return redirect('admin_approval_list')

from django.http import JsonResponse
from django.db.models import Count

def get_district_crops(request, district_id):
    """AJAX endpoint to get popular crops in a district."""
    district = get_object_or_404(District, pk=district_id)
    
    # Find crops cultivated by farmers in this district
    popular_crops = FarmerCrop.objects.filter(
        user__profile__location=district
    ).values('crop_id').annotate(
        count=Count('crop_id')
    ).order_by('-count')
    
    crop_list = []
    for item in popular_crops:
        crop = Crop.objects.get(pk=item['crop_id'])
        crop_list.append({
            'id': crop.id,
            'name': crop.name,
            'count': item['count']
        })
        
    return JsonResponse({
        'district': district.name,
        'popular_crops': crop_list
    })
