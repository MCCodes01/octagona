from fights.models import UpcomingFight
try:
    f = UpcomingFight.objects.last()
    if f:
        print(f"ID: {f.upcoming_fight_id}")
        print(f"Before: {f.event_location}")
        f.event_location = "TEST LOCATION"
        f.save()
        f.refresh_from_db()
        print(f"After: {f.event_location}")
    else:
        print("No fights found")
except Exception as e:
    print(f"Error: {e}")
