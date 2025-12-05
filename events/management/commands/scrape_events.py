import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import json
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Scrape upcoming UFC events'
    
    def handle(self, *args, **options):
        def get_fighter_details(fighter_url):
            """Scrape fighter details from their profile page"""
            try:
                res = requests.get(fighter_url)
                soup = BeautifulSoup(res.content, 'html.parser')
                
                # Image
                image_tag = soup.find('img', class_='hero-profile__image')
                image_url = image_tag['src'] if image_tag else None
                
                # Stats
                stats = {}
                
                # Win Streak
                streak_tag = soup.find('div', class_='hero-profile__stat-numb')
                stats['win_streak'] = streak_tag.get_text().strip() if streak_tag else "0"
                
                # Physical stats
                stat_divs = soup.find_all('div', class_='c-bio__field')
                for div in stat_divs:
                    label = div.find('div', class_='c-bio__label')
                    value = div.find('div', class_='c-bio__text')
                    if label and value:
                        key = label.get_text().strip().lower()
                        val = value.get_text().strip()
                        if 'height' in key: stats['height'] = val
                        elif 'weight' in key: stats['weight'] = val
                        elif 'reach' in key: stats['reach'] = val
                        elif 'stance' in key: stats['stance'] = val
                        elif 'age' in key: stats['age'] = val
                
                return image_url, stats
            except Exception as e:
                print(f"Error scraping fighter details: {e}")
                return None, {}

        def scrape_fight_card(event_url):
            """Scrape the fight card from an event page"""
            try:
                res = requests.get(event_url)
                soup = BeautifulSoup(res.content, 'html.parser')
                
                fights = []
                
                # Find all fight cards
                fight_cards = soup.select('.c-listing-fight')
                
                for card in fight_cards:
                    fighters = card.select('.c-listing-fight__corner-name a')
                    if len(fighters) >= 2:
                        f1_href = fighters[0]['href']
                        f1_url = f1_href if f1_href.startswith('http') else "https://www.ufc.com" + f1_href
                        f1_name = fighters[0].get_text().strip()
                        
                        f2_href = fighters[1]['href']
                        f2_url = f2_href if f2_href.startswith('http') else "https://www.ufc.com" + f2_href
                        f2_name = fighters[1].get_text().strip()
                        
                        # Get details
                        f1_img, f1_stats = get_fighter_details(f1_url)
                        f2_img, f2_stats = get_fighter_details(f2_url)
                        
                        # Get weight class
                        weight_class = card.find('div', class_='c-listing-fight__class-text')
                        weight_class = weight_class.get_text().strip() if weight_class else ""
                        
                        fights.append({
                            "fighter1": {
                                "name": f1_name,
                                "url": f1_url,
                                "image": f1_img,
                                "stats": f1_stats
                            },
                            "fighter2": {
                                "name": f2_name,
                                "url": f2_url,
                                "image": f2_img,
                                "stats": f2_stats
                            },
                            "weight_class": weight_class
                        })
                        
                return fights
            except Exception as e:
                print(f"Error scraping fight card: {e}")
                return []

        cur_time = datetime.now()
        res = requests.get('https://www.ufc.com/events')
        soup = BeautifulSoup(res.content, 'html.parser')

        articles = soup.select("article.c-card-event--result")
        print(f"Found {len(articles)} events")

        # find upcoming event within 7 days
        upcoming_events = []
        
        for a in articles:
            date_tag = a.find("div", class_="c-card-event--result__date")
            if not date_tag:
                continue

            ev_date_ts = date_tag.get("data-main-card-timestamp")
            if not ev_date_ts:
                continue

            ev_time = datetime.fromtimestamp(int(ev_date_ts))

            # Filter for next 14 days
            if ev_time > cur_time and ev_time <= cur_time + timedelta(days=14):
                a_tag = a.find("a", href=lambda h: h and h.startswith("/event/"))
                if a_tag:
                    name_tag = a.find("h3", class_="c-card-event--result__headline") or a_tag
                    event_name = name_tag.get_text().strip() if name_tag else "Unknown Event"
                    
                    location_tag = a.find("div", class_="c-card-event--result__location")
                    location = location_tag.get_text().strip().replace('\n', ' ') if location_tag else "TBD"
                    
                    event_url = f"https://www.ufc.com{a_tag['href']}"
                    
                    print(f"Found upcoming event: {event_name} on {ev_time}")
                    
                    # Save Card to DB
                    from events.models import UpcomingFightCard
                    from fights.models import UpcomingFight
                    from fighters.models import Fighter
                    
                    card, created = UpcomingFightCard.objects.update_or_create(
                        event_name=event_name,
                        event_date=ev_time.date(),
                        defaults={'location': location}
                    )
                    
                    print("Scraping fight card...")
                    fights = scrape_fight_card(event_url)
                    
                    for i, fight in enumerate(fights):
                        try:
                            # Helper to save fighter
                            def save_fighter(f_data):
                                name_parts = f_data['name'].split()
                                first = name_parts[0]
                                last = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ""
                                stats = f_data.get('stats', {})
                                
                                # Try to find by name first
                                fighter = Fighter.objects.filter(first_name__iexact=first, last_name__iexact=last).first()
                                if not fighter:
                                    fighter = Fighter(first_name=first, last_name=last, url=f_data.get('url', ''))
                                
                                # Only update stats if they are missing in the DB
                                if not fighter.image_url and 'image' in f_data:
                                    fighter.image_url = f_data.get('image')
                                
                                if 'win_streak' in stats:
                                    try:
                                        fighter.win_streak = int(stats['win_streak'])
                                    except: pass

                                # For physical stats, only update if the DB field is empty/null
                                if not fighter.height and 'height' in stats: fighter.height = stats['height']
                                if not fighter.weight and 'weight' in stats: fighter.weight = stats['weight']
                                if not fighter.reach and 'reach' in stats: fighter.reach = stats['reach']
                                if not fighter.stance and 'stance' in stats: fighter.stance = stats['stance']
                                if not fighter.age and 'age' in stats: fighter.age = stats['age']
                                
                                fighter.save()
                                return fighter

                            f1 = save_fighter(fight['fighter1'])
                            f2 = save_fighter(fight['fighter2'])
                            
                            # Save Fight
                            print(f"DEBUG: Updating fight {i} for {event_name} with location: {location}")
                            UpcomingFight.objects.update_or_create(
                                card=card,
                                fighter1=f1,
                                fighter2=f2,
                                defaults={
                                    'weight_class': fight['weight_class'],
                                    'fight_order': i,
                                    'event_location': location
                                }
                            )
                        except Exception as e:
                            print(f"Error saving fight {i}: {e}")
                            
                    print(f"Saved {len(fights)} fights to database for {event_name}")

        if not upcoming_events:
            print("No upcoming events found in the next 7 days")