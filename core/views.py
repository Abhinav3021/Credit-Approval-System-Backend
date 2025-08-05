from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import (
    CustomerRegistrationSerializer,
    LoanEligibilitySerializer,
    LoanCreationSerializer,
    LoanDetailSerializer,
    CustomerLoanItemSerializer # Import the new serializer
)
from .models import Customer, Loan
from django.db.models import Sum, F # Import F
from django.utils import timezone
from decimal import Decimal
import datetime

class CustomerRegistrationView(APIView):
    """
    API endpoint for customer registration.
    Handles creation of new customer accounts and calculates approved_limit.
    """
    def post(self, request):
        serializer = CustomerRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            customer = serializer.save()
            return Response({
                "customer_id": customer.customer_id,
                "name": f"{customer.first_name} {customer.last_name}",
                "approved_limit": customer.approved_limit,
                "phone_number": customer.phone_number,
                "message": "Customer registered successfully."
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoanEligibilityCheckView(APIView):
    """
    API endpoint for checking loan eligibility.
    Calculates credit score and determines eligibility and interest rate.
    """
    def post(self, request):
        serializer = LoanEligibilitySerializer(data=request.data)
        if serializer.is_valid():
            customer_id = serializer.validated_data['customer_id']
            loan_amount = serializer.validated_data['loan_amount']
            tenure = serializer.validated_data['tenure']

            try:
                customer = Customer.objects.get(customer_id=customer_id)
            except Customer.DoesNotExist:
                return Response({"message": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

            # Calculate credit score
            credit_score = customer.calculate_credit_score()

            # Determine interest rate based on credit score
            interest_rate = Decimal('0.0')
            if credit_score > 80:
                interest_rate = Decimal('5.0')
            elif credit_score > 60:
                interest_rate = Decimal('8.0')
            elif credit_score > 40:
                existing_high_interest_loans = customer.loans.filter(interest_rate__gt=Decimal('10.0')).exists()
                if existing_high_interest_loans:
                    interest_rate = Decimal('12.0')
                else:
                    interest_rate = Decimal('10.0')
            else:
                return Response({
                    "customer_id": customer.customer_id,
                    "loan_approved": False,
                    "message": "Loan not approved due to low credit score."
                }, status=status.HTTP_200_OK)

            total_outstanding_debt = customer.current_debt

            if (total_outstanding_debt + loan_amount) > customer.approved_limit:
                return Response({
                    "customer_id": customer.customer_id,
                    "loan_approved": False,
                    "message": "Loan not approved as total loan amount exceeds approved limit."
                }, status=status.HTTP_200_OK)

            monthly_interest_rate_decimal = (interest_rate / Decimal('12')) / Decimal('100')
            
            if monthly_interest_rate_decimal == 0:
                monthly_installment = loan_amount / tenure
            else:
                monthly_installment = (
                    loan_amount *
                    monthly_interest_rate_decimal *
                    (Decimal('1') + monthly_interest_rate_decimal)**tenure
                ) / ((Decimal('1') + monthly_interest_rate_decimal)**tenure - Decimal('1'))

            return Response({
                "customer_id": customer.customer_id,
                "loan_approved": True,
                "interest_rate": interest_rate,
                "monthly_installment": round(monthly_installment, 2),
                "message": "Loan approved."
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoanCreationView(APIView):
    """
    API endpoint for creating a new loan.
    Requires customer_id, loan_amount, tenure, and interest_rate.
    """
    def post(self, request):
        serializer = LoanCreationSerializer(data=request.data)
        if serializer.is_valid():
            loan = serializer.save()

            return Response({
                "loan_id": loan.loan_id,
                "customer_id": loan.customer.customer_id,
                "loan_approved": True,
                "loan_amount": loan.loan_amount,
                "interest_rate": loan.interest_rate,
                "tenure": loan.tenure,
                "monthly_installment": loan.monthly_repayment,
                "message": "Loan created successfully."
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoanDetailView(APIView):
    """
    API endpoint to view details of a specific loan.
    """
    def get(self, request, loan_id):
        try:
            loan = Loan.objects.get(loan_id=loan_id)
        except Loan.DoesNotExist:
            return Response({"message": "Loan not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = LoanDetailSerializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)

class CustomerLoansView(APIView):
    """
    API endpoint to view all current loan details for a specific customer.
    """
    def get(self, request, customer_id):
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({"message": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)

        # Filter for current/active loans: tenure - emis_paid_on_time > 0
        current_loans = customer.loans.annotate(
            repayments_remaining=F('tenure') - F('emis_paid_on_time')
        ).filter(repayments_remaining__gt=0)

        serializer = CustomerLoanItemSerializer(current_loans, many=True) # Use many=True for a list of objects
        return Response(serializer.data, status=status.HTTP_200_OK)