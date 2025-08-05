from django.db import models
from django.utils import timezone
from django.db.models import Sum # Import Sum for aggregation

class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20, unique=True)
    monthly_salary = models.DecimalField(max_digits=10, decimal_places=2)
    approved_limit = models.DecimalField(max_digits=10, decimal_places=2)
    current_debt = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.customer_id})"

    def calculate_credit_score(self):
        """
        Calculates the credit score for the customer based on past loan data.
        Credit Score Rules:
        1. Past Loans paid on time: If the customer has paid all past EMIs on time, the credit score is good.
        2. No of loans: If the number of past loans is > X (e.g., 5), the credit score is average.
        3. Loan activity in current year: If there is no loan activity in the current year, the credit score is poor.
        4. Loan approved volume: If the sum of current loans is > approved_limit, the credit score is poor.
        """
        score = 100 # Start with a perfect score and deduct based on rules

        # Rule 1: Past Loans paid on time
        # Check if there are any loans where EMIs paid on time is less than tenure
        # This implies not all past EMIs were paid on time for some loans
        if self.loans.filter(emis_paid_on_time__lt=models.F('tenure')).exists():
            score -= 20 # Deduct for not paying all past EMIs on time

        # Rule 2: No of loans
        total_loans = self.loans.count()
        if total_loans > 5: # Example threshold
            score -= 10 # Deduct for having too many loans

        # Rule 3: Loan activity in current year
        current_year = timezone.now().year
        if not self.loans.filter(start_date__year=current_year).exists():
            score -= 5 # Deduct for no loan activity in current year

        # Rule 4: Loan approved volume (sum of current active loans vs approved_limit)
        # Assuming 'current active loans' means loans that are not fully repaid
        # For simplicity, we'll consider all loans that are not fully paid as current debt
        # The assignment mentions `current_debt` in the Customer model, which should ideally track this.
        # Let's use the sum of outstanding loan amounts for this rule.
        # Sum of outstanding principal for active loans
        # This requires a more complex calculation if `monthly_repayment` includes interest.
        # For simplicity for this rule, let's consider the `current_debt` field as the sum of outstanding loans.
        if self.current_debt > self.approved_limit:
            score -= 30 # Significant deduction if current debt exceeds approved limit

        return score


class Loan(models.Model):
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.DecimalField(max_digits=10, decimal_places=2)
    tenure = models.IntegerField()
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    monthly_repayment = models.DecimalField(max_digits=10, decimal_places=2)
    emis_paid_on_time = models.IntegerField(default=0)
    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"Loan {self.loan_id} for {self.customer.first_name} {self.customer.last_name}"

    @property
    def repayments_left(self):
        # Calculate remaining EMIs. This will be more complex if partial payments are involved.
        # For simplicity, assuming full EMIs are paid.
        return self.tenure - self.emis_paid_on_time