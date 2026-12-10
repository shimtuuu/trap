from django.urls import path

from . import views

urlpatterns = [
    path('', views.catalog, name='catalog'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/set-client/', views.cart_set_client, name='cart_set_client'),
    path('cart/add/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:index>/', views.cart_remove, name='cart_remove'),
    path('cart/update/<int:index>/', views.cart_update, name='cart_update'),
    path('cart/confirm/', views.cart_confirm, name='cart_confirm'),
    path('cart/cancel/', views.cart_cancel, name='cart_cancel'),
    path('orders/', views.orders_list, name='orders_list'),
    path('orders/add/', views.order_add, name='order_add'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
    path('orders/<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('orders/<int:pk>/edit/date/', views.order_edit_date, name='order_edit_date'),
    path('orders/<int:pk>/edit/item/<int:item_id>/remove/', views.order_remove_item, name='order_remove_item'),
    path('api/products/', views.api_products, name='api_products'),
]
