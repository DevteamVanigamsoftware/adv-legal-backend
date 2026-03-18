# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class BarChart(models.Model):
    supply_agt = models.BigIntegerField(blank=True, null=True)
    project_id = models.BigIntegerField(blank=True, null=True)
    non_disclosure_agreement = models.TextField(blank=True, null=True)
    real_estate_agt = models.TextField(blank=True, null=True)
    nda_or_non_compete_agt = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'bar_chart'
