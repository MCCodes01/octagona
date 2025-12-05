from django.core.management.base import BaseCommand
from fights.models import Fight, Prediction
from fighters.models import Fighter
import requests
import os

class Command(BaseCommand):
    help = 'Backfill predictions for historical fights'

    def handle(self, *args, **options):
        ai_host = os.getenv('AI_MODEL_HOST', 'ai-model-service')
        ai_port = os.getenv('AI_MODEL_PORT', '5000')
        api_url = f"http://{ai_host}:{ai_port}/api/predict"

        fights = Fight.objects.all()
        total = fights.count()
        self.stdout.write(f"Found {total} historical fights to process")

        processed = 0
        skipped = 0
        errors = 0
        
        self.stdout.write("Starting loop...")
        for i, fight in enumerate(fights):
            if i < 5:
                self.stdout.write(f"Processing fight {fight.fight_id}: {fight.bout}")
                
            try:
                # Check if prediction exists
                if Prediction.objects.filter(fight=fight).exists():
                    skipped += 1
                    continue

                # Parse bout string "Fighter 1 vs. Fighter 2"
                bout_parts = fight.bout.split(' vs. ')
                if len(bout_parts) != 2:
                    # Try " vs " without dot
                    bout_parts = fight.bout.split(' vs ')
                    
                if len(bout_parts) != 2:
                    self.stdout.write(self.style.WARNING(f"Could not parse bout string for fight {fight.fight_id}: {fight.bout}"))
                    errors += 1
                    continue
                    
                f1_name = bout_parts[0].strip()
                f2_name = bout_parts[1].strip()
                
                def find_fighter(name):
                    # Try to split into first/last
                    parts = name.split(' ')
                    if len(parts) >= 2:
                        first = parts[0]
                        last = " ".join(parts[1:])
                        f = Fighter.objects.filter(first_name__iexact=first, last_name__iexact=last).first()
                        if f: return f
                    
                    # Try partial match on last name
                    f = Fighter.objects.filter(last_name__icontains=name.split()[-1]).first()
                    if f: return f
                    
                    # Try nickname
                    f = Fighter.objects.filter(nickname__icontains=name).first()
                    return f

                f1 = find_fighter(f1_name)
                f2 = find_fighter(f2_name)
                
                if not f1 or not f2:
                    self.stdout.write(self.style.WARNING(f"Could not find fighters for fight {fight.fight_id}: {f1_name} vs {f2_name}"))
                    errors += 1
                    continue
                    
                # Call AI API
                payload = {
                    'fighter1_id': f1.fighter_id,
                    'fighter2_id': f2.fighter_id
                }
                
                response = requests.post(api_url, json=payload, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    
                    # Get event date safely
                    event_date = None
                    try:
                        if fight.event:
                            event_date = fight.event.date
                    except Exception:
                        pass # Event might be missing or invalid FK

                    # Create Prediction
                    pred = Prediction(
                        fight=fight,
                        fighter1=f1,
                        fighter2=f2,
                        fighter1_win_probability=data['fighter1_win_probability'],
                        fighter2_win_probability=data['fighter2_win_probability'],
                        model_version=data.get('model_version'),
                        prediction_summary=data.get('summary'),
                        event_date=event_date,
                        is_completed=True, # Historical fights are completed
                        actual_winner=None # We need to determine this from fight.outcome
                    )
                    
                    pred.save()
                    processed += 1
                    if processed % 10 == 0:
                        self.stdout.write(f"Processed {processed} fights...")
                else:
                    self.stdout.write(self.style.ERROR(f"API Error for fight {fight.fight_id}: {response.text}"))
                    errors += 1
                    
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing fight {fight.fight_id}: {e}"))
                errors += 1

        self.stdout.write(self.style.SUCCESS(f"Backfill complete. Processed: {processed}, Skipped: {skipped}, Errors: {errors}"))
