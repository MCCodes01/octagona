from fights.models import UpcomingFight
from events.models import UpcomingFightCard

print("Starting manual update of event locations...")

cards = UpcomingFightCard.objects.all()
print(f"Found {cards.count()} cards")

for card in cards:
    print(f"Processing card: {card.event_name} (ID: {card.card_id}) - Location: {card.location}")
    
    fights = UpcomingFight.objects.filter(card=card)
    print(f"  Found {fights.count()} fights for this card")
    
    if not card.location:
        print("  Skipping update (no location in card)")
        continue
        
    for fight in fights:
        print(f"    Updating fight {fight.upcoming_fight_id}...")
        fight.event_location = card.location
        fight.save()
        print(f"    Saved fight {fight.upcoming_fight_id}. New location: {fight.event_location}")

print("Update complete.")
