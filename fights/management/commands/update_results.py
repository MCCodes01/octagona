from django.core.management.base import BaseCommand
from fights.models import UpcomingFight, Prediction
from fighters.models import Fighter
from django.utils import timezone

class Command(BaseCommand):
    help = 'Update the result of a fight and mark prediction as correct/incorrect'

    def add_arguments(self, parser):
        parser.add_argument('upcoming_fight_id', type=int, help='ID of the upcoming fight')
        parser.add_argument('winner_name', type=str, help='Name or Nickname of the winner (partial match allowed)')

    def handle(self, *args, **options):
        fight_id = options['upcoming_fight_id']
        winner_name = options['winner_name']

        try:
            fight = UpcomingFight.objects.get(upcoming_fight_id=fight_id)
        except UpcomingFight.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Fight with ID {fight_id} not found'))
            return

        # Find the winner among the two fighters
        f1 = fight.fighter1
        f2 = fight.fighter2
        
        winner = None
        if winner_name.lower() in f1.full_name.lower() or (f1.nickname and winner_name.lower() in f1.nickname.lower()):
            winner = f1
        elif winner_name.lower() in f2.full_name.lower() or (f2.nickname and winner_name.lower() in f2.nickname.lower()):
            winner = f2
            
        if not winner:
            self.stdout.write(self.style.ERROR(f'Could not match "{winner_name}" to {f1.full_name} or {f2.full_name}'))
            return

        self.stdout.write(self.style.SUCCESS(f'Identified winner: {winner.full_name}'))

        # Update predictions
        predictions = Prediction.objects.filter(upcoming_fight=fight)
        if not predictions.exists():
            self.stdout.write(self.style.WARNING('No predictions found for this fight'))
            return

        for pred in predictions:
            pred.actual_winner = winner
            pred.is_completed = True
            
            # Determine if prediction was correct
            # Logic: If prob > 50% for the winner, it's correct.
            if winner == f1:
                pred.is_correct = pred.fighter1_win_probability > 50
            else:
                pred.is_correct = pred.fighter2_win_probability > 50
                
            # Set event date if missing (for history)
            if not pred.event_date and fight.card:
                pred.event_date = fight.card.event_date
                
            pred.save()
            
            result_str = "CORRECT" if pred.is_correct else "INCORRECT"
            self.stdout.write(self.style.SUCCESS(f'Prediction {pred.prediction_id} updated: {result_str}'))

