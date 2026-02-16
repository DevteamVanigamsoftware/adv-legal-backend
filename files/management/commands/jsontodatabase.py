"""
Import json data from JSON file to Datababse
"""
import os
import json
from django.core.management.base import BaseCommand
from datetime import datetime
from aavanam.settings import BASE_DIR
from files.models import Worksheet


class Command(BaseCommand):
    def import_field_from_file(self):
        data_folder = os.path.join(BASE_DIR, 'media/Upload_file/Json')
        # for data_file in os.listdir(data_folder):
        with open(os.path.join(data_folder, 'Classification.json'), encoding='utf-8') as data_file:
            data = json.loads(data_file.read())
            print("data", data)
            classification = data.get("Classification")
            # print(classification)
            for data_object in classification:
                name = data_object.get('Name')
                field = data_object.get("Fields")
                print(field)
                for field_object in field:
                    field_name = field_object.get('Name', None)
                    field_id = field_object.get('Id', None)
                    created_at = datetime.now()
                    try:
                        field, created = Worksheet.objects.get_or_create(
                            field_name=field_name,
                            field_id=field_id,
                            classification_name=name,
                            created_at=created_at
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
        self.import_field_from_file()