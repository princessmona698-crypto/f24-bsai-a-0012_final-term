from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Ticket(models.Model):
    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='Medium',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    # PROTECT: a category cannot be deleted while tickets still use it.
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    # CASCADE: deleting a user also deletes the tickets they reported.
    reporter = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.title} ({self.priority})'

    def get_absolute_url(self):
        return reverse('ticket_detail', kwargs={'pk': self.pk})
