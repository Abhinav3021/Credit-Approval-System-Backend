import pandas as pd
from background_task import background
from django.db import transaction
from django.utils import timezone
import os
from .models import Customer, Loan
import math

# Get the base directory of the Django project
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

@background(schedule=0) # schedule=0 means run immediately
def ingest_customer_data_task():
    """
    Background task to ingest customer data from customer_data.xlsx.
    """
    file_path = os.path.join(BASE_DIR, 'customer_data.xlsx')
    print(f"Attempting to ingest customer data from: {file_path}")

    if not os.path.exists(file_path):
        print(f"Error: customer_data.xlsx not found at {file_path}")
        return

    try:
        df = pd.read_excel(file_path)
        print(f"Read {len(df)} rows from customer_data.xlsx")

        with transaction.atomic():
            for index, row in df.iterrows():
                monthly_salary = float(row['monthly_salary'])
                # Calculate approved_limit: 36 * monthly_salary, rounded to nearest lakh
                # 1 lakh = 100,000
                approved_limit = math.ceil((36 * monthly_salary) / 100000) * 100000

                customer, created = Customer.objects.update_or_create(
                    customer_id=row['customer_id'], # Use customer_id as a unique identifier for update_or_create
                    defaults={
                        'first_name': row['first_name'],
                        'last_name': row['last_name'],
                        'phone_number': str(row['phone_number']), # Ensure phone number is string
                        'monthly_salary': monthly_salary,
                        'approved_limit': approved_limit,
                        'current_debt': float(row.get('current_debt', 0.00)), # Handle missing column gracefully
                    }
                )
                if created:
                    print(f"Created customer: {customer.first_name} {customer.last_name}")
                else:
                    print(f"Updated customer: {customer.first_name} {customer.last_name}")

            print("Customer data ingestion complete.")
    except Exception as e:
        print(f"Error ingesting customer data: {e}")

@background(schedule=0)
def ingest_loan_data_task():
    """
    Background task to ingest loan data from loan_data.xlsx.
    """
    file_path = os.path.join(BASE_DIR, 'loan_data.xlsx')
    print(f"Attempting to ingest loan data from: {file_path}")

    if not os.path.exists(file_path):
        print(f"Error: loan_data.xlsx not found at {file_path}")
        return

    try:
        df = pd.read_excel(file_path)
        print(f"Read {len(df)} rows from loan_data.xlsx")

        with transaction.atomic():
            for index, row in df.iterrows():
                try:
                    customer = Customer.objects.get(customer_id=row['customer id'])
                except Customer.DoesNotExist:
                    print(f"Skipping loan {row['loan id']}: Customer with ID {row['customer id']} not found.")
                    continue

                # Convert dates to timezone-aware objects if they are not already
                start_date = pd.to_datetime(row['start date']).date() if pd.notna(row['start date']) else None
                end_date = pd.to_datetime(row['end date']).date() if pd.notna(row['end date']) else None

                loan, created = Loan.objects.update_or_create(
                    loan_id=row['loan id'], # Use loan_id as a unique identifier for update_or_create
                    defaults={
                        'customer': customer,
                        'loan_amount': float(row['loan amount']),
                        'tenure': int(row['tenure']),
                        'interest_rate': float(row['interest rate']),
                        'monthly_repayment': float(row['monthly repayment (emi)']),
                        'emis_paid_on_time': int(row['EMIs paid on time']),
                        'start_date': start_date,
                        'end_date': end_date,
                    }
                )
                if created:
                    print(f"Created loan: {loan.loan_id} for customer {customer.customer_id}")
                else:
                    print(f"Updated loan: {loan.loan_id} for customer {customer.customer_id}")

            print("Loan data ingestion complete.")
    except Exception as e:
        print(f"Error ingesting loan data: {e}")
