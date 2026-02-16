# from django import db
from files.models import Worksheet
from django.core.management.base import BaseCommand
# from files.databasetozuva import Zuvaallpdf

class Command(BaseCommand):
    def import_field(self):
        # instance = Worksheet.objects.values('field_name')[0]
        field = Worksheet.objects.filter(classification_name="Non-Disclosure Agreement")
        print(field)
        data = field.values_list("field_name", flat=True)
        print(data)
        field_name = []
        for item in data:
            field_name.append(item)
        print(field_name)
        # Zuvaallpdf(field_name)


        # for data in field:
        #     print(data.values())

        
        # data = Worksheet.objects.all()
        # print(data)
        # my_data = Worksheet.objects.filter(classification_name__contains= 'MSA')
        # number_data = my_data.count()
        # print(my_data)
        # print(number_data)

    def handle(self, *args, **options):
        """
        Call the function to import data
        """
        self.import_field()