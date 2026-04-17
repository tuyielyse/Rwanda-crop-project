from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('crops/', views.crop_list, name='crop_list'),
    path('crops/<int:pk>/', views.crop_detail, name='crop_detail'),
    path('recommend/', views.recommend, name='recommend'),
    path('recommend/save/', views.save_recommendation, name='save_recommend'),
    path('reports/', views.saved_reports, name='saved_reports'),
    path('pending-approval/', views.pending_approval, name='pending_approval'),
    path('admin-approvals/', views.admin_approval_list, name='admin_approval_list'),
    path('approve-user/<int:profile_id>/', views.approve_user, name='approve_user'),
    path('recommend/export/<int:district_id>/', views.export_recommendations_csv, name='export_csv'),
    path('my-farm/', views.farm_setup, name='farm_setup'),
    path('farmers/', views.farmer_list, name='farmer_list'),
    path('api/district-crops/<int:district_id>/', views.get_district_crops, name='api_district_crops'),
]
