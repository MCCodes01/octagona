from typing import TYPE_CHECKING
from django.db import models

if TYPE_CHECKING:
    from fights.models import Fight

# Create your models here.


class Event(models.Model):
    """
    Represents general information regarding an entire UFC event.
    """

    if TYPE_CHECKING:
        fights: models.Manager["Fight"]

    name = models.CharField(max_length=128)
    date = models.DateField()
    location = models.CharField(max_length=64)
    url = models.CharField(max_length=128)

    def __str__(self):
        return self.name


class UpcomingFightCard(models.Model):
    card_id = models.AutoField(primary_key=True)
    event_name = models.CharField(max_length=255)
    event_date = models.DateField()
    location = models.CharField(max_length=255, null=True)
    is_processed = models.BooleanField(default=False)
    last_updated = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'upcoming_fight_cards'

    def __str__(self):
        return f"{self.event_name} ({self.event_date})"