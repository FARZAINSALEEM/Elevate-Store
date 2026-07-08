from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'orders', views.OrderViewSet, basename='order')

urlpatterns = [
    path('', include(router.urls)),
    path('register/', views.register_user, name='register_user'),
    # Use the custom token view here!
    path('login/', views.CustomAuthToken.as_view(), name='api_token_auth'), 
    path('admin/dashboard/', views.admin_dashboard_stats, name='admin_dashboard'),
]