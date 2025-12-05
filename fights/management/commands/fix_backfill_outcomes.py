from django.core.management.base import BaseCommand
from fights.models import Prediction

class Command(BaseCommand):
    help = 'Fix actual_winner and is_correct for backfilled predictions'

    def handle(self, *args, **options):
        predictions = Prediction.objects.filter(is_completed=True)
        total = predictions.count()
        self.stdout.write(f"Found {total} predictions to fix")

        updated = 0
        for pred in predictions:
            fight = pred.fight
            if not fight:
                continue

            outcome = fight.outcome
            actual_winner = None
            
            if outcome == 'W/L':
                actual_winner = pred.fighter1
            elif outcome == 'L/W':
                actual_winner = pred.fighter2
            elif outcome == 'D/D' or outcome == 'NC/NC':
                # Draw or No Contest
                pass
            
            pred.actual_winner = actual_winner
            
            if actual_winner:
                # Determine if prediction was correct
                predicted_winner = pred.fighter1 if pred.fighter1_win_probability > 50 else pred.fighter2
                pred.is_correct = (predicted_winner == actual_winner)
            else:
                # For draws/NC, we can leave is_correct as None or False
                pred.is_correct = False # Or None? Let's say False for accuracy calc if we want strict accuracy
                # But usually draws are excluded. 
                # If I set it to False, accuracy drops. 
                # If I set to None, it might be excluded from count if dashboard filters.
                # Dashboard does: {% if pred.is_correct %}...
                pass

            pred.save()
            updated += 1
            
            if updated % 100 == 0:
                self.stdout.write(f"Updated {updated} predictions...")

        self.stdout.write(self.style.SUCCESS(f"Successfully updated {updated} predictions"))
