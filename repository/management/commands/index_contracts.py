import json
from django.core.management.base import BaseCommand
from repository.models import Repository
from elasticsearch import Elasticsearch
from django.db import connection

from django_tenants.utils import schema_context,connection


class Command(BaseCommand):
    help = 'Index contracts into Elasticsearch'

    def handle(self, *args, **options):
        es = Elasticsearch("http://localhost:9200")
        index_name = 'contracts'

        # Set the schema context properly
        connection.set_schema('tenant_00001')
        contracts = Repository.objects.all()

        for obj in contracts:
            try:
                raw_clauses = obj.clauses_text
                clauses = {}

                if isinstance(raw_clauses, str):
                    try:
                        clauses = json.loads(raw_clauses)
                    except json.JSONDecodeError:
                        self.stderr.write(self.style.ERROR(f"Contract {obj.id}: invalid JSON, skipping"))
                        continue
                elif isinstance(raw_clauses, dict):
                    clauses = raw_clauses
                else:
                    continue

                document = {
                    "contract_name": obj.contract_name or "Unknown",
                    "clause_text": "".join([v for v in clauses.values() if isinstance(v, str)]),
                    "file_path": obj.file_path,
                    "Effective_date": clauses.get("Effective Date", obj.Effective_date),
                    "Expirey_date": clauses.get("Termination Date", obj.Expirey_date),
                    "document_name": clauses.get("Document Name", obj.document_name),
                    "parties": clauses.get("Parties", obj.parties),
                    "governing_law": clauses.get("Governing Law", "")
                }

                es.index(index=index_name, id=obj.id, document=document)
                self.stdout.write(self.style.SUCCESS(f"Indexed contract {obj.id}"))

            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Failed to index contract {obj.id}: {e}"))
