
from django.urls import path
from .views import (
    CustomerRegistrationView,
    LoanEligibilityCheckView,
    LoanCreationView,
    LoanDetailView,
    CustomerLoansView # Import the new view
)

urlpatterns = [
    path('register', CustomerRegistrationView.as_view(), name='register_customer'),
    path('check-eligibility', LoanEligibilityCheckView.as_view(), name='check_eligibility'),
    path('create-loan', LoanCreationView.as_view(), name='create_loan'),
    path('view-loan/<int:loan_id>', LoanDetailView.as_view(), name='view_loan_detail'),
    path('view-loans/<int:customer_id>', CustomerLoansView.as_view(), name='view_customer_loans'), # New customer loans endpoint
]