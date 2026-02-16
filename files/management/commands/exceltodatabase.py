import pandas as pd  
from django.core.management.base import BaseCommand
from files.models import CatalogTable

class Command(BaseCommand):
    def import_from_excel_file(self):
        data = pd.read_excel('Upload_file/Excel/fieldsWithcontract_with_prompts_updated.xlsx')
        # data = pd.read_excel('Upload_file/Excel/fieldsWithcontract.xlsx')
        # data = pd.read_excel('Upload_file/Excel/ZuvaFieldGroups.xlsx')
        # data = pd.read_excel('/mnt/d/fields_output.xlsx')
        lenth = len(data)
        print("Lenth", lenth)
        data_val = data.values
        print("data_val", data_val)
        for r in range(lenth):
            field_name = data_val[r][1]
            field_id = data_val[r][0]
            field_group = data_val[r][2]
            original_prompt = data_val[r][3]
            current_prompt = data_val[r][4]
            field_full_clause = data_val[r][5]
            print("FieldName", field_name)
            print("FieldId", field_id)
            print("field_Group", field_group)
            # fields = field_group.split(';')
            contract = str(field_group)[1:-1]
            res = contract.replace("'","")
            fields = [group.strip() for group in res.split(',')]
            # fields = res.split(',')
            for group in fields:
                print("Group", group)
                try:
                    field, created = CatalogTable.objects.get_or_create(
                        field_name=field_name,
                        field_id=field_id,
                        contract_type=group,
                        original_prompt = original_prompt,
                        current_prompt = current_prompt,
                        field_full_clause = field_full_clause
                    )
                    if created:
                        field.save()
                        display_format = "\nField, {}, has been saved."
                        print(display_format.format(field))
                except Exception as ex:
                    print(str(ex))
                    msg = "\n\nSomething went wrong saving this field: {}\n{}".format(field_name, str(ex))
                    print(msg)
       
    def handle(self, *args, **options):
        """
        Call the function to import data
        """
        self.import_from_excel_file()
