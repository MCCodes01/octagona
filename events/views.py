from django.shortcuts import render
from events.models import Event, UpcomingFightCard
from fighters.models import Fighter
from datetime import date
import os
from django.conf import settings

def home_events(request):
    # past 10 events
    past_events = Event.objects.order_by('-date')[:10]
    
    # upcoming event from DB
    event_name = None
    event_date = None
    event_location = None
    fights = []
    
    # Find next upcoming card
    next_card = UpcomingFightCard.objects.filter(event_date__gte=date.today()).order_by('event_date').first()
    
    if next_card:
        event_name = next_card.event_name
        event_date = next_card.event_date.strftime("%B %d, %Y")
        event_location = next_card.location
        
        print(f"Loaded upcoming event from DB: {event_name}")
        
        # Get fights
        db_fights = next_card.fights.all().order_by('fight_order')
        
        for fight in db_fights:
            # Get latest prediction
            pred = fight.prediction.order_by('-created_at').first()
            
            f_data = {
                'weight_class': fight.weight_class,
                'fighter1': fight.fighter1,
                'fighter2': fight.fighter2,
                'has_prediction': False,
                'fighter1_prob': 50,
                'fighter2_prob': 50
            }
            
            if pred:
                f_data['has_prediction'] = True
                f_data['fighter1_prob'] = pred.fighter1_win_probability
                f_data['fighter2_prob'] = pred.fighter2_win_probability
            
            fights.append(f_data)
            
        print(f"Loaded {len(fights)} fights from DB")
            
    else:
        print("No upcoming event found in database")
    
    context = {
        'event_name': event_name,
        'event_date': event_date,
        'event_location': event_location,
        'fights': fights,
        'past_events': past_events
    }

    return render(request, 'events/home.html', context)

from django.db.models import Q
from fights.models import Prediction

def prediction_dashboard(request):
    query = request.GET.get('q', '')
    
    # Base queryset: Completed predictions for stats
    completed_preds = Prediction.objects.filter(is_completed=True)
    
    total_predictions = completed_preds.count()
    correct_predictions = completed_preds.filter(is_correct=True).count()
    
    accuracy = 0
    if total_predictions > 0:
        accuracy = (correct_predictions / total_predictions) * 100
        
    # Predictions list (can include pending if searching, or just history)
    # Let's show all history (completed) by default, or search results
    
    if query:
        predictions = Prediction.objects.filter(
            Q(fighter1__first_name__icontains=query) | 
            Q(fighter1__last_name__icontains=query) |
            Q(fighter1__nickname__icontains=query) |
            Q(fighter2__first_name__icontains=query) |
            Q(fighter2__last_name__icontains=query) |
            Q(fighter2__nickname__icontains=query)
        ).order_by('-event_date', '-created_at')
    else:
        predictions = Prediction.objects.all().order_by('-event_date', '-created_at')[:50] # Limit to 50 recent
        
    context = {
        'total_predictions': total_predictions,
        'correct_predictions': correct_predictions,
        'accuracy': accuracy,
        'predictions': predictions,
        'query': query
    }
    
    return render(request, 'events/prediction_dashboard.html', context)