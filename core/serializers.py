from rest_framework import serializers
from .models import Customer, Loan
import math
from decimal import Decimal
from django.utils import timezone

class CustomerRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'phone_number', 'monthly_salary']

    def create(self, validated_data):
        monthly_salary = validated_data['monthly_salary']
        approved_limit = math.ceil((36 * monthly_salary) / 100000) * 100000
        validated_data['approved_limit'] = approved_limit
        validated_data['current_debt'] = 0.00

        customer = Customer.objects.create(**validated_data)
        return customer

class LoanEligibilitySerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    tenure = serializers.IntegerField()
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)

class LoanCreationSerializer(serializers.ModelSerializer):
    customer_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Loan
        fields = ['customer_id', 'loan_amount', 'tenure', 'interest_rate']

    def validate(self, data):
        try:
            customer = Customer.objects.get(customer_id=data['customer_id'])
            data['customer'] = customer
        except Customer.DoesNotExist:
            raise serializers.ValidationError("Customer with this ID does not exist.")

        if data['loan_amount'] <= 0:
            raise serializers.ValidationError("Loan amount must be positive.")
        if data['tenure'] <= 0:
            raise serializers.ValidationError("Tenure must be positive.")
        if data['interest_rate'] < 0:
            raise serializers.ValidationError("Interest rate cannot be negative.")

        return data

    def create(self, validated_data):
        customer = validated_data.pop('customer')
        loan_amount = validated_data['loan_amount']
        tenure = validated_data['tenure']
        interest_rate = validated_data['interest_rate']

        monthly_interest_rate_decimal = (interest_rate / Decimal('12')) / Decimal('100')

        if monthly_interest_rate_decimal == 0:
            monthly_repayment = loan_amount / tenure
        else:
            monthly_repayment = (
                loan_amount *
                monthly_interest_rate_decimal *
                (Decimal('1') + monthly_interest_rate_decimal)**tenure
            ) / ((Decimal('1') + monthly_interest_rate_decimal)**tenure - Decimal('1'))

        validated_data['monthly_repayment'] = round(monthly_repayment, 2)
        validated_data['emis_paid_on_time'] = 0
        validated_data['start_date'] = timezone.now().date()
        validated_data['end_date'] = validated_data['start_date'] + timezone.timedelta(days=int(tenure * 30.4375))

        loan = Loan.objects.create(customer=customer, **validated_data)

        customer.current_debt += loan.loan_amount
        customer.save()

        return loan

# Reusing CustomerDetailSerializer for nested customer info
class CustomerDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['customer_id', 'first_name', 'last_name', 'phone_number', 'age']

    age = serializers.SerializerMethodField()

    def get_age(self, obj):
        return 30 # Placeholder age

# Reusing LoanDetailSerializer for individual loan items in the list
class LoanDetailSerializer(serializers.ModelSerializer):
    customer = CustomerDetailSerializer(read_only=True)

    class Meta:
        model = Loan
        fields = [
            'loan_id', 'customer', 'loan_amount', 'interest_rate',
            'monthly_repayment', 'tenure', 'repayments_left'
        ]

# New Serializer for the list of loan items for a customer
# This serializer will be used for the list of loan items, as specified in the assignment.
# It should contain: loan_id, loan_amount, interest_rate, monthly_installment, repayments_left
class CustomerLoanItemSerializer(serializers.ModelSerializer):
    monthly_installment = serializers.DecimalField(source='monthly_repayment', max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Loan
        fields = [
            'loan_id', 'loan_amount', 'interest_rate',
            'monthly_installment', 'repayments_left'
        ]
