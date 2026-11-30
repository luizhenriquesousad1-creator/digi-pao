from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from catalog.models import Category, Product
from .models import Order, OrderItem


User = get_user_model()


class CheckoutTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='cliente_teste',
            password='senha_teste_123'
        )

        self.category = Category.objects.create(
            name='Categoria de teste'
        )

        self.product = Product.objects.create(
            name='Pão de Queijo',
            category=self.category,
            sale_unit=Product.SaleUnit.KILOGRAM,
            price=Decimal('16.00'),
            stock_quantity=Decimal('5.000'),
            manage_stock=True,
        )

        self.client.force_login(self.user)

    def test_checkout_decreases_stock(self):
        session = self.client.session

        session['cart'] = {
            str(self.product.id): {
                'quantity': '0.600'
            }
        }

        session.save()

        response = self.client.post(
            reverse('orders:checkout'),
            {
                'fulfillment_method': Order.FulfillmentMethod.PICKUP,
                'payment_method': Order.PaymentMethod.PIX,
                'delivery_address': '',
            }
        )

        self.assertEqual(response.status_code, 302)

        order = Order.objects.get()

        self.assertEqual(order.customer, self.user)
        self.assertEqual(order.items.count(), 1)

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock_quantity,
            Decimal('4.400')
        )

        self.assertEqual(self.client.session.get('cart'), {})

    def test_checkout_rejects_insufficient_stock(self):
            self.product.stock_quantity = Decimal('0.500')
            self.product.save()

            session = self.client.session

            session['cart'] = {
                str(self.product.id): {
                    'quantity': '0.600'
                }
            }

            session.save()

            response = self.client.post(
                reverse('orders:checkout'),
                {
                    'fulfillment_method': Order.FulfillmentMethod.PICKUP,
                    'payment_method': Order.PaymentMethod.PIX,
                    'delivery_address': '',
                }
            )

            self.assertEqual(response.status_code, 302)
            self.assertEqual(Order.objects.count(), 0)
            self.assertEqual(OrderItem.objects.count(), 0)

            self.product.refresh_from_db()

            self.assertEqual(
                self.product.stock_quantity,
                Decimal('0.500')
            )