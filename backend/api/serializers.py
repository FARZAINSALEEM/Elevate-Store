from rest_framework import serializers
from .models import Product, Order, OrderItem

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class OrderItemSerializer(serializers.ModelSerializer):
    # This allows the frontend to show the actual product name instead of just the ID
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price']

class OrderSerializer(serializers.ModelSerializer):
    # Nested serializer to include all items associated with this order
    items = OrderItemSerializer(many=True, read_only=True)
    # Get the username of the user who placed the order
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 
            'user', 
            'user_name', 
            'total_price', 
            'status', 
            'shipping_address', 
            'phone_number', 
            'cnic', 
            'payment_method', 
            'created_at', 
            'items'
        ]
        read_only_fields = ['user', 'total_price']