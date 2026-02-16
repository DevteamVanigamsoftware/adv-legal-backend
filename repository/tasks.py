# import json
# import os
# from celery import shared_task
# # from celery.utils.log import get_task_logger
 
# # logger = get_task_logger(__name__)

 
# # @shared_task
# # def simpletask():
# #     # logger.info("I run every 30 seconds using Celery Beat")
# #     print("I run every 30 seconds using Celery Beat")
# #     return "Done"

# from datetime import timedelta
# from django.utils.timezone import now
# from .models import Repository, NotificationRule, Notification
# import dateparser
# from django_tenants.utils import schema_context
# from django.contrib.auth import get_user_model
# from customers.models import Client
# from projects.models import ProjectFile,Projects
# UserModel = get_user_model()
# from django.core.mail import send_mail
# from django.conf import settings

# def parse_expiry_date(expiry_str):
#     print("expiry_str", expiry_str)
#     # Try to parse the expiry string to a date
#     if not expiry_str:
#         return None
#     parsed_date = dateparser.parse(expiry_str)
#     if parsed_date:
#         return parsed_date.date()
#     return None


# def load_json_file_safely(file_path):
#     encodings_to_try = ['utf-8', 'utf-16', 'iso-8859-1']
#     for encoding in encodings_to_try:
#         try:
#             with open(file_path, 'r', encoding=encoding) as f:
#                 return json.load(f)
#         except UnicodeDecodeError:
#             print(f"UnicodeDecodeError using encoding: {encoding}")
#         except json.JSONDecodeError:
#             print(f"JSONDecodeError using encoding: {encoding}")
#         except Exception as e:
#             print(f"Other error while using encoding {encoding}: {e}")
#     print(f"Failed to decode JSON file with known encodings: {file_path}")
#     return None

# def deduplicate_key_value_pairs(fields):
#     seen = set()
#     unique_fields = []

#     for field in fields:
#         key = field.get("key")
#         value = field.get("value")
#         identifier = (key, value)

#         if identifier not in seen:
#             seen.add(identifier)
#             unique_fields.append(field)

#     return unique_fields

# def normalize_key(key):
#     if not key:
#         return ""
#     return key.replace("“", "\"").replace("”", "\"")

# @shared_task
# def run_expiry_notifications():
#     tenants = Client.objects.all()
#     print("tenant", tenants)
#     for tenant in tenants:
#         with schema_context(tenant.schema_name):
#             print(f"[Tenant] Running expiry checks for schema: {tenant.schema_name}")
#             # with schema_context('tenant_00006'):
#             user = UserModel.objects.all()
#             print("users", user)
#             today = now().date()
#             rules = NotificationRule.objects.filter(rule_type="EXPIRY_REMINDER", enabled=True)
#             print("rules", rules)
#             repositories = Repository.objects.select_related("project").all()
            
#             print("repositories", repositories)
            
#             for repo in repositories:
#                 project = repo.project
#                 print("project", project)
#                 if not project:
#                     continue
#                 files =ProjectFile.objects.filter(project=repo.project)

#                 for file in files:
#                     if not file or not file.file_path:
#                         continue

#                     base_dir = os.path.dirname(file.file_path.path)
#                     base_filename = os.path.splitext(os.path.basename(file.file_path.path))[0]
#                     json_file_path = os.path.join(base_dir, 'json', f"{base_filename}.json")
#                     print(f"Processing file: {base_filename}, JSON path: {json_file_path}")

#                     if not os.path.exists(json_file_path):
#                         print(f"file not found:{json_file_path}")
#                         continue
                    
#                     json_data =load_json_file_safely(json_file_path)

#                     if not json_data:
#                         continue

#                     if not isinstance(json_data,list):
#                         print(f"Invalid JSON format (not a list): {json_file_path}")
#                         continue

#                     value_data=[]
#                     metadata=[]
#                     all_fields=[]

#                     for item in json_data:
#                         content_text = item.get("content",{}).get("text","").strip()
#                         if content_text:
#                             value_data.append(content_text)

#                             form_components = item.get("position", {}).get("form", {}).get("components", [])

#                             key_label_pairs=[{
#                                 "key":comp.get("key"),
#                                 "label":comp.get("label"),
#                                 "value":comp.get("defaultValue")
#                             } for comp in form_components if comp.get("defaultValue")]

#                             metadata.append({
#                                 "text": content_text,
#                                 "fields": key_label_pairs
#                             })

#                             seen_keys=set()

#                             unique_fields = []
#                             for comp in form_components:
#                                 key=comp.get("key")
#                                 value = comp.get("defaultValue")
#                                 if key and value and key not in seen_keys:
#                                     unique_fields.append({
#                                         "key": key,
#                                         "label": comp.get("label"),
#                                         "value": value

#                                     })
#                                     seen_keys.add(key)
#                                     all_fields.extend(unique_fields)
#                     all_fields= deduplicate_key_value_pairs(all_fields)
#                     if not value_data:
#                         continue

#                     expiry_date = None
#                     for field in all_fields:
#                         key = field["key"]
#                         if key and "maturity_date" in key and "termination_date" in key:
#                             expiry_date = field["value"]
#                             break
#                     document_title = next((field["value"] for field in all_fields if field["key"] == "document_title"), None)
                
#                     for rule in rules:
#                         target_date = today + timedelta(days=rule.days_before)
#                         # target_date = today
#                         print("target_date", target_date)

#                         # Get all contracts (you'll filter later)
#                         contracts = Repository.objects.all()
                        
#                         print("contract", contracts)

#             #     for contract in contracts:
#                     parsed_expiry = parse_expiry_date(expiry_date)
#                     print("parsed_expiry", parsed_expiry)
                    
#                     if parsed_expiry == target_date:
#                         exists = Notification.objects.filter(
#                             repository=repo,
#                             rule_type="EXPIRY_REMINDER",
#                             message__icontains=str(expiry_date)
#                         ).exists()

#                         print("exists:", exists)
#                         subject= rule.rule_type
#                         from_email= from_email = settings.DEFAULT_FROM_EMAIL
#                         recipient_list = ['psudheer791@gmail.com']
#                         message=f"""
#                         <html>
#                         <body>
#                             <p>Hi <b>User</b>,</p>
#                             <p>Your <span style="color:blue;">{document_title}</span> having a file name {file.file_name} will be expired soon.</p>
#                             <p>
#                                The contract expiry date is <span style="color:red;">{expiry_date}</span> please do the need full 
#                             </p>
#                             <p>Thanks,</p> 
#                             <p>The Aavanam-Document-Viewer team</p>
#                         </body>
#                         </html>
#                         """
#                         send_mail(subject,'',from_email,recipient_list,html_message=message)
#                         if not exists:
#                             Notification.objects.create(
#                                 repository=repo,
#                                 rule_type="EXPIRY_REMINDER",
#                                 title=f"Expiry Alert: {document_title}",
#                                 message=f"The contract '{file.file_name}' will expire on {parsed_expiry}.",
#                             )


import json
import os
from celery import shared_task
from datetime import timedelta
from django.utils.timezone import now
from django.core.mail import send_mail
from django.conf import settings
from .models import Repository, NotificationRule, Notification
import dateparser
from django_tenants.utils import schema_context
from django.contrib.auth import get_user_model
from customers.models import Client
from projects.models import ProjectFile

UserModel = get_user_model()


# Field key mapping for each NotificationRule type
RULE_FIELD_KEYS = {
    "EXPIRY_REMINDER": ["maturity_date", "termination_date", "expiry_date"],
    "PAYMENT_DUE": ["payment_due_date", "due_date","period"],
    "COMPLIANCE": ["compliance_due_date"],
    "PERFORMANCE": ["performance_milestone_date"],
    "AMENDMENT": ["amendment_deadline"],
    "RISK": ["risk_clause_trigger_date"],
    "AUDIT": ["review_schedule", "audit_date"],
}


def parse_expiry_date(expiry_str):
    print("expiry_str", expiry_str)
    if not expiry_str:
        return None
    parsed_date = dateparser.parse(expiry_str)
    return parsed_date.date() if parsed_date else None


def load_json_file_safely(file_path):
    encodings_to_try = ['utf-8', 'utf-16', 'iso-8859-1']
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading JSON ({encoding}): {e}")
    return None


def deduplicate_key_value_pairs(fields):
    seen = set()
    unique_fields = []
    for field in fields:
        key = field.get("key")
        value = field.get("value")
        identifier = (key, value)
        if identifier not in seen:
            seen.add(identifier)
            unique_fields.append(field)
    return unique_fields


@shared_task
def run_expiry_notifications():
    tenants = Client.objects.all()
    for tenant in tenants:
        with schema_context(tenant.schema_name):
            print(f"[Tenant] Running expiry checks for schema: {tenant.schema_name}")
            today = now().date()
            rules = NotificationRule.objects.filter(enabled=True)
            repositories = Repository.objects.select_related("project").all()

            for repo in repositories:
                project = repo.project
                if not project:
                    continue

                files = ProjectFile.objects.filter(project=project)

                for file in files:
                    if not file or not file.file_path:
                        continue

                    base_dir = os.path.dirname(file.file_path.path)
                    base_filename = os.path.splitext(os.path.basename(file.file_path.path))[0]
                    json_file_path = os.path.join(base_dir, 'json', f"{base_filename}.json")

                    if not os.path.exists(json_file_path):
                        print(f"JSON file not found: {json_file_path}")
                        continue

                    json_data = load_json_file_safely(json_file_path)
                    if not isinstance(json_data, list):
                        continue

                    all_fields = []
                    for item in json_data:
                        form_components = item.get("position", {}).get("form", {}).get("components", [])
                        seen_keys = set()
                        unique_fields = []

                        for comp in form_components:
                            key = comp.get("key")
                            value = comp.get("defaultValue")
                            if key and value and key not in seen_keys:
                                unique_fields.append({
                                    "key": key,
                                    "label": comp.get("label"),
                                    "value": value
                                })
                                seen_keys.add(key)

                        all_fields.extend(unique_fields)

                    all_fields = deduplicate_key_value_pairs(all_fields)
                    if not all_fields:
                        continue

                    document_title = next(
                        (field["value"] for field in all_fields if field["key"] == "document_title"), None
                    )

                    for rule in rules:
                        field_keys = RULE_FIELD_KEYS.get(rule.rule_type, [])
                        target_date = today + timedelta(days=rule.days_before)

                        matched_value = None
                        for field in all_fields:
                            key = field["key"]
                            if key and any(k in key for k in field_keys):
                                matched_value = field["value"]
                                break

                        if not matched_value:
                            continue

                        parsed_date = parse_expiry_date(matched_value)
                        if parsed_date != target_date:
                            continue

                        exists = Notification.objects.filter(
                            repository=repo,
                            rule_type=rule.rule_type,
                            message__icontains=str(matched_value)
                        ).exists()

                        if not exists:
                            Notification.objects.create(
                                repository=repo,
                                rule_type=rule.rule_type,
                                title=f"{rule.get_rule_type_display()} Alert: {document_title or 'Untitled'}",
                                message=f"The contract '{file.file_name}' has a {rule.get_rule_type_display()} on {parsed_date}.",
                                filename=f"{file.file_name}"
                            )

                            subject = rule.get_rule_type_display()
                            from_email = settings.DEFAULT_FROM_EMAIL
                            # recipient_list = ['psudheer791@gmail.com']  # Customize per user later
                            recipient_list = [rule.notification_email] if rule.notification_email else ['sudheer@vanigamsoftware.com']
                            message = f"""
                            <html>
                            <body>
                                <p>Hi <b>User</b>,</p>
                                <p>Your document <span style="color:blue;">{document_title or 'Untitled'}</span> in file <b>{file.file_name}</b> has a relevant date for <b>{rule.get_rule_type_display()}</b>.</p>
                                <p>
                                   The date is <span style="color:red;">{matched_value}</span> — please take necessary action.
                                </p>
                                <p>Thanks,</p> 
                                <p>The Aavanam Document Viewer Team</p>
                            </body>
                            </html>
                            """
                            send_mail(subject, '', from_email, recipient_list, html_message=message)
