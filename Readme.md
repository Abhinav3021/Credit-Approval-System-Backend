# Credit Approval System Backend

This repository contains the backend for a Credit Approval System, built with Django and Django REST Framework, orchestrated using Docker Compose. It includes functionalities for customer registration, loan eligibility checks, loan creation, and viewing loan details, with data ingestion handled by background tasks.

## Table of Contents

- [Features](#features)
- [Prerequisites](#prerequisites) 
- [Project Structure](#project-structure)
- [Setup and Running the Application](#setup-and-running-the-application)
- [API Endpoints](#api-endpoints)
- [Data Ingestion](#data-ingestion)

## Features

- **Customer Registration**: Register new customers with their details.
- **Loan Eligibility Check**: Determine loan eligibility and applicable interest rates based on credit score.
- **Loan Creation**: Create new loan records and update customer debt.
- **View Loan Details**: Retrieve comprehensive details for a specific loan.
- **View Customer Loans**: Get a list of all current loans for a given customer.
- **Dockerized Environment**: All services (Web, Worker, Database) are containerized for easy setup and deployment.
- **Background Tasks**: Initial data ingestion is handled asynchronously using django-background-tasks.

## Prerequisites

Before you begin, ensure you have the following installed on your system:

- **Docker**: [Install Docker](https://docs.docker.com/get-docker/)
- **Docker Compose**: [Install Docker Compose](https://docs.docker.com/compose/install/) (usually comes with Docker Desktop)

## Project Structure

```
.
├── credit_approval_system/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/
│   ├── migrations/
│   ├── management/
│   │   └── commands/
│   │       └── ingest_data.py  # Custom command for data ingestion
│   ├── models.py
│   ├── serializers.py
│   ├── tasks.py              # Background tasks for data ingestion
│   ├── views.py
│   └── apps.py
├── customer_data.xlsx      # Initial customer data (create this file)
├── loan_data.xlsx          # Initial loan data (create this file)
├── Dockerfile
├── requirements.txt
├── docker-compose.yml
└── manage.py
```

## Setup and Running the Application

Follow these steps meticulously to set up and run the application:

### 1. Clone the Repository (if applicable)

```bash
git clone <your-repository-url>
cd credit_approval_system # Or your project root directory
```

### 2. Create Excel Data Files

Place `customer_data.xlsx` and `loan_data.xlsx` in the root directory of your project (the same level as `manage.py` and `docker-compose.yml`).

**Example `customer_data.xlsx` content:**

```
| customer_id | first_name | last_name | phone_number | monthly_salary | approved_limit | current_debt |
|-------------|------------|-----------|--------------|----------------|----------------|--------------|
| 1           | John       | Doe       | 5551112222   | 50000.00       | 1800000.00     | 0.00         |
| 2           | Jane       | Smith     | 5553334444   | 75000.00       | 2700000.00     | 0.00         |
```

**Example `loan_data.xlsx` content:**

```
| customer_id | loan_id | loan_amount | tenure | interest_rate | monthly_repayment (emi) | EMIs paid on time | start_date | end_date   |
|-------------|---------|-------------|--------|---------------|-------------------------|-------------------|------------|------------|
| 1           | 101     | 500000.00   | 12     | 10.00         | 43900.00                | 6                 | 2023-01-01 | 2024-01-01 |
| 2           | 102     | 750000.00   | 24     | 11.50         | 35000.00                | 12                | 2022-06-15 | 2024-06-15 |
| 1           | 103     | 200000.00   | 6      | 9.00          | 34000.00                | 0                 | 2024-05-01 | 2024-11-01 |
```

### 3. Stop and Remove All Existing Docker Containers and Volumes

This ensures a clean environment.

```bash
docker-compose down --volumes
```

### 4. Build Docker Images

This step compiles your application code into Docker images.

```bash
docker-compose build
```

### 5. Start Only the Database Service

It's crucial to ensure the database is fully ready before other services connect.

```bash
docker-compose up -d db
```

### 6. Wait for the Database to be Healthy

Monitor the database service status.

```bash
docker-compose ps
```

Wait until you see `(healthy)` next to `credit_approval_system-db-1` (or similar name).

### 7. Run Database Migrations

Apply all necessary database schema changes.

```bash
docker-compose run --rm web python manage.py migrate
```

### 8. Run Custom Data Ingestion Command

This schedules the Excel data ingestion tasks.

```bash
docker-compose run --rm web python manage.py ingest_data
```

### 9. Bring Up All Services

Start your Django web server and the background task worker.

```bash
docker-compose up
```

You should see logs from both web and worker services. The worker will process the ingestion tasks.

## API Endpoints

The API will be accessible at `http://localhost:8000/`.

### Customer Registration

- **Endpoint**: `/register`
- **Method**: `POST`
- **Body**:
  ```json
  {
      "first_name": "Test",
      "last_name": "User",
      "phone_number": "9876543210",
      "monthly_salary": 60000.00
  }
  ```
- **Response**: `customer_id`, `name`, `approved_limit`, `phone_number`, `message`

### Loan Eligibility Check

- **Endpoint**: `/check-eligibility`
- **Method**: `POST`
- **Body**:
  ```json
  {
      "customer_id": 1,
      "loan_amount": 100000.00,
      "tenure": 12
  }
  ```
- **Response**: `customer_id`, `loan_approved` (boolean), `interest_rate` (if approved), `monthly_installment` (if approved), `message`

### Loan Creation

- **Endpoint**: `/create-loan`
- **Method**: `POST`
- **Body**:
  ```json
  {
      "customer_id": 1,
      "loan_amount": 100000.00,
      "tenure": 12,
      "interest_rate": 8.0
  }
  ```
- **Response**: `loan_id`, `customer_id`, `loan_approved`, `loan_amount`, `interest_rate`, `tenure`, `monthly_installment`, `message`

### View Loan Details

- **Endpoint**: `/view-loan/<loan_id>` (e.g., `/view-loan/101`)
- **Method**: `GET`
- **Response**: `loan_id`, `customer` (JSON object), `loan_amount`, `interest_rate`, `monthly_repayment`, `tenure`, `repayments_left`

### View Customer Loans

- **Endpoint**: `/view-loans/<customer_id>` (e.g., `/view-loans/1`)
- **Method**: `GET`
- **Response**: List of loan items, each with `loan_id`, `loan_amount`, `interest_rate`, `monthly_installment`, `repayments_left`

## Data Ingestion

The initial customer and loan data are ingested from `customer_data.xlsx` and `loan_data.xlsx` files located in the project root. This process is managed by background tasks:

- **`core/tasks.py`**: Contains `ingest_customer_data_task` and `ingest_loan_data_task` which read the Excel files using pandas and save data to the Customer and Loan models.

- **`core/management/commands/ingest_data.py`**: A custom Django management command that schedules these background tasks. You run this command manually after migrations.

- **worker service**: The worker Docker service continuously processes these scheduled background tasks, performing the actual data ingestion.