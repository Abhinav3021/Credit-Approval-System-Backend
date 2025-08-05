from django.core.management.base import BaseCommand
from core.tasks import ingest_customer_data_task, ingest_loan_data_task
from background_task.models import Task # Needed to check if tasks are already scheduled

class Command(BaseCommand):
    help = 'Ingests initial customer and loan data into the database using background tasks.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting data ingestion process...'))

        # Check if tasks are already scheduled to prevent multiple runs
        if not Task.objects.filter(task_name='core.tasks.ingest_customer_data_task').exists():
            ingest_customer_data_task()
            self.stdout.write(self.style.SUCCESS('Scheduled customer data ingestion task.'))
        else:
            self.stdout.write(self.style.WARNING('Customer data ingestion task already scheduled/run.'))

        if not Task.objects.filter(task_name='core.tasks.ingest_loan_data_task').exists():
            ingest_loan_data_task()
            self.stdout.write(self.style.SUCCESS('Scheduled loan data ingestion task.'))
        else:
            self.stdout.write(self.style.WARNING('Loan data ingestion task already scheduled/run.'))

        self.stdout.write(self.style.SUCCESS('Data ingestion tasks scheduled. Run `docker-compose up` to process them.'))

