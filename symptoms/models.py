from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class SymptomLog(models.Model):
    patient_id = models.CharField(max_length=64, db_index=True)
    symptom_description = models.TextField()
    severity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    # Timezone-aware; defaults to "now" but can be set explicitly (demo/test data).
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['timestamp', 'id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(severity__gte=1, severity__lte=10),
                name='severity_between_1_and_10',
            )
        ]

    def __str__(self):
        return f'{self.patient_id} @ {self.timestamp:%Y-%m-%d %H:%M:%S} (severity {self.severity})'
