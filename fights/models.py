from django.db import models
from events.models import Event
from fighters.models import Fighter

# Create your models here.


class Fight(models.Model):
    """
    Represents information regarding an entire fight (or bout) that occurred in an `Event`.
    """

    fight_id = models.AutoField(primary_key=True)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="fights"
    )

    bout = models.CharField(max_length=128)
    outcome = models.CharField(max_length=8)
    weight_class = models.CharField(max_length=128)
    method = models.CharField(max_length=32)
    round = models.IntegerField()
    time = models.CharField(max_length=8)
    time_format = models.CharField(max_length=32)
    referee = models.CharField(max_length=32, null=True)
    details = models.CharField(max_length=256, null=True)
    url = models.CharField(max_length=128)

    class Meta:
        db_table = 'fights'

    def __str__(self):
        return self.bout


class FightStat(models.Model):
    """
    Represents statistics for a `Fighter` in a single round of a `Fight`.
    """

    fight = models.ForeignKey(
        Fight,
        on_delete=models.CASCADE,
        related_name="stats"
    )
    fighter = models.ForeignKey(
        Fighter,
        on_delete=models.CASCADE,
        related_name="stats"
    )

    class Meta:
        db_table = 'fight_stats'

    knockdowns = models.IntegerField()
    submission_attempts = models.IntegerField()
    reversals = models.IntegerField()
    control_time = models.IntegerField()
    takedowns = models.IntegerField()
    takedowns_attempted = models.IntegerField()

    total_strikes = models.IntegerField()
    total_strikes_attempted = models.IntegerField()
    sig_strikes = models.IntegerField()
    sig_strikes_attempted = models.IntegerField()
    head_strikes = models.IntegerField()
    head_strikes_attempted = models.IntegerField()
    body_strikes = models.IntegerField()
    body_strikes_attempted = models.IntegerField()
    leg_strikes = models.IntegerField()
    leg_strikes_attemped = models.IntegerField()
    distance_strikes = models.IntegerField()
    distance_strikes_attempted = models.IntegerField()
    clinch_strikes = models.IntegerField()
    clinch_strikes_attempted = models.IntegerField()
    ground_strikes = models.IntegerField()
    ground_strikes_attemped = models.IntegerField()

    def __str__(self):
        return f"{self.fighter} stats for {self.fight.bout}: round {self.fight.round}"


class UpcomingFight(models.Model):
    upcoming_fight_id = models.AutoField(primary_key=True)
    card = models.ForeignKey('events.UpcomingFightCard', on_delete=models.CASCADE, related_name='fights')
    fighter1 = models.ForeignKey(Fighter, on_delete=models.CASCADE, related_name='upcoming_fights_as_f1')
    fighter2 = models.ForeignKey(Fighter, on_delete=models.CASCADE, related_name='upcoming_fights_as_f2')
    weight_class = models.CharField(max_length=128, null=True)
    fight_order = models.IntegerField(null=True)
    bout_type = models.CharField(max_length=64, null=True)
    event_location = models.CharField(max_length=255, null=True)

    class Meta:
        db_table = 'upcoming_fights'

    def __str__(self):
        return f"{self.fighter1} vs {self.fighter2}"


class Prediction(models.Model):
    prediction_id = models.AutoField(primary_key=True)
    upcoming_fight = models.ForeignKey(UpcomingFight, on_delete=models.CASCADE, related_name='prediction', null=True)
    fight = models.ForeignKey(Fight, on_delete=models.CASCADE, related_name='prediction', null=True)
    fighter1 = models.ForeignKey(Fighter, on_delete=models.CASCADE, related_name='predictions_as_f1')
    fighter2 = models.ForeignKey(Fighter, on_delete=models.CASCADE, related_name='predictions_as_f2')
    fighter1_win_probability = models.DecimalField(max_digits=5, decimal_places=2)
    fighter2_win_probability = models.DecimalField(max_digits=5, decimal_places=2)
    model_version = models.CharField(max_length=32, null=True)
    prediction_summary = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    actual_winner = models.ForeignKey(Fighter, on_delete=models.SET_NULL, null=True, related_name='won_predictions')
    is_correct = models.BooleanField(null=True)
    is_completed = models.BooleanField(default=False)
    event_date = models.DateField(null=True)

    class Meta:
        db_table = 'predictions'
