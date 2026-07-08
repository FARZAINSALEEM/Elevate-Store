from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import timedelta
from .models import Product, Order, OrderItem
from .serializers import ProductSerializer, OrderSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    # Allow anyone to view, but only admins to edit
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Order.objects.all()
        return Order.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        # Handle custom order creation with stock deduction
        items_data = request.data.get('items', [])
        total_price = request.data.get('total_price', 0)
        shipping_address = request.data.get('shipping_address', '')

        order = Order.objects.create(
            user=request.user,
            total_price=total_price,
            shipping_address=shipping_address
        )

        for item in items_data:
            product = Product.objects.get(id=item['id'])
            quantity = item['quantity']
            
            # Deduct stock
            if product.stock >= quantity:
                product.stock -= quantity
                product.save()
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=item['price']
            )

        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_user(request):
    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')

    if not username or not password:
        return Response({'error': 'Username and password required'}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(username=username, email=email, password=password)
    token, _ = Token.objects.get_or_create(user=user)
    
    return Response({
        'token': token.key,
        'user': {'id': user.id, 'username': user.username, 'is_staff': user.is_staff}
    }, status=status.HTTP_201_CREATED)

class CustomAuthToken(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')
        
        user = authenticate(username=username, password=password)
        
        if user is not None:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user': {
                    'id': user.pk,
                    'username': user.username,
                    'is_staff': user.is_staff
                }
            })
        else:
            return Response({'error': 'Invalid Credentials'}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_dashboard_stats(request):
    total_sales = Order.objects.aggregate(Sum('total_price'))['total_price__sum'] or 0
    total_orders = Order.objects.count()
    low_stock_products = Product.objects.filter(stock__lt=10).count()
    
    # Simple sales data for the last 7 days
    last_week = timezone.now() - timedelta(days=7)
    sales_data = Order.objects.filter(created_at__gte=last_week) \
        .extra({'day': "date(created_at)"}) \
        .values('day') \
        .annotate(total=Sum('total_price')) \
        .order_by('day')

    return Response({
        'total_sales': total_sales,
        'total_orders': total_orders,
        'low_stock_alerts': low_stock_products,
        'sales_graph': list(sales_data)
    })