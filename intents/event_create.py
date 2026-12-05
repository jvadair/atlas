from voice import ask, say
from . import IntentError
from ._rules import *
from config import config
from datetime import datetime, timedelta, date
import caldav
from timefhuman import timefhuman
from difflib import get_close_matches
from zoneinfo import ZoneInfo
from dateutil import parser as date_parser
import re

# Compiled regex for calendar name normalization
CALENDAR_NAME_PATTERN = re.compile(r'my\s+(\w+)\s+calendar', re.IGNORECASE)

EXAMPLES = [
    "create a meeting tomorrow at 3pm",
    "schedule a doctor appointment on Friday at 10am",
    "add event lunch with John tomorrow at noon",
    "create calendar event team meeting next Monday at 2pm",
    "schedule dinner with family Saturday at 7pm",
    "add a call with client tomorrow at 4pm",
    "create event gym session tomorrow morning",
    "schedule dentist appointment next Tuesday at 9am",
    "put lunch at 9pm thursday on my calendar"
    "make an event from 9 to 10 pm today on my personal calendar"
]

RULES = {
    StartsWith("schedule"),
    StartsWith("create calendar event"),
    StartsWith("create event"),
    StartsWith("create an event"),
    StartsWith("make an event")
}


def extract_parameters(prompt, ner) -> dict:
    # Normalize calendar name phrases for better NER extraction
    prompt = normalize_calendar_name(prompt)

    # Extract entities using NER
    entities = ner.predict_entities(prompt, ['date', 'time', 'event_name', 'calendar'])

    # Parse entities from list format
    event_title = extract_title(entities, prompt)
    calendars = extract_entities_by_label(entities, 'calendar')
    # Determine calendar name
    calendar_name = calendars[0] if calendars else 'Atlas'
    # datetimes = extract_entities_by_label(entities, 'date', 'time', field=None)

    if not event_title:
        event_title = ask("Sorry, could you repeat the event title for me?")

    # Parse date and time using timefhuman
    # if datetimes:
    #     datetext = text[datetimes[0]['start']:]  # Should strip everything before the first time phrase
    # else:
    #     datetext = text
    # print(datetext)
    dtstart, dtend = parse_datetime(prompt)
    print(entities)
    print(dtstart)
    print(dtend)

    if not dtstart:
        print("Error: Could not determine event date/time")
        return

    # Determine if all-day event
    is_all_day = isinstance(dtstart, date) and not isinstance(dtstart, datetime)

    return {
        "calendar_name": calendar_name,
        "event_title": event_title,
        "dtstart": dtstart,
        "dtend": dtend,
        "is_all_day": is_all_day
    }


def run(prompt: str, calendar_name: str|None, event_title: str, dtstart: datetime|str, dtend: datetime|str|None, is_all_day: bool):
    if dtend is None:
        dtend = dtstart
    # Connect to CalDAV server
    try:
        # Parse string inputs to datetime objects
        if isinstance(dtstart, str):
            dtstart = date_parser.parse(dtstart)
        if isinstance(dtend, str):
            dtend = date_parser.parse(dtend)

        server_url = config.calendar.server()
        username = config.calendar.username()
        password = config.calendar.password()

        client = caldav.DAVClient(url=server_url, username=username, password=password)
        principal = client.principal()
        all_calendars = principal.calendars()

        # Find or create the calendar
        calendar = get_or_create_calendar(all_calendars, principal, calendar_name)
        
        if not calendar:
            say(f"I couldn't find the calendar named {calendar} so I'm putting the event on the default 'Atlas' calendar")
            calendar = get_or_create_calendar(all_calendars, principal, 'Atlas')

        # Apply timezone from config
        timezone_str = config.calendar.timezone()
        timezone = ZoneInfo(timezone_str)
        
        # Localize datetimes with timezone
        if isinstance(dtstart, datetime):
            dtstart = dtstart.replace(tzinfo=timezone)
        if isinstance(dtend, datetime):
            dtend = dtend.replace(tzinfo=timezone)

        # Create event
        event = calendar.save_event(
            dtstart=dtstart,
            dtend=dtend,
            summary=event_title
        )

        if is_all_day:
            print(f"Event created: {event_title} on {dtstart.strftime('%Y-%m-%d')} (all-day)")
            say(f"Alright, I made an event titled {event_title} on {dtstart.strftime('%B %-d')}")
        else:
            print(f"Event created: {event_title} from {dtstart.strftime('%Y-%m-%d %H:%M')} to {dtend.strftime('%Y-%m-%d %H:%M')}")
            if dtend - dtstart > timedelta(days=1):
                say(f"Alright, I made an event titled {event_title} from {dtstart.strftime('%B %-d')} {format_time(dtstart)} to {dtend.strftime('%B %-d')} {format_time(dtend)}")
            else:
                say(f"Alright, I made an event titled {event_title} on {dtstart.strftime('%B %-d')} from {format_time(dtstart)} to {format_time(dtend)}")


    except Exception as e:
        print(f"Error creating CalDAV event: {e}")
        raise IntentError("Sorry, there was an error creating the event.")


def normalize_calendar_name(text: str) -> str:
    """Normalize calendar name phrases for better extraction"""
    # Replace "my [name] calendar" with "my calendar named [name]"
    return CALENDAR_NAME_PATTERN.sub(r'my calendar named \1', text)


def extract_entities_by_label(entities: list, label: str, *labels: str, field: str | None = 'text') -> list:
    """Extract all entities with a specific label from NER output"""
    labels = labels + (label,)
    if field:
        return [e[field] for e in entities if e['label'] in labels]
    return [e for e in entities if e['label'] in labels]


def extract_title(entities: list, text: str) -> str:
    """Extract event title from NER entities or fallback to text parsing"""
    titles = extract_entities_by_label(entities, 'event_name')
    if titles:
        return titles[0]
    return simple_extract_title(text, entities)


def simple_extract_title(text: str, entities: list = None) -> str:
    """Extract event title from text, removing trigger words and entities"""
    if text.startswith("put"):
        text.replace("put", "")
    if text.startswith("make"):
        text.replace("make", "")
    title = (text
             .replace("create a", "")
             .replace("schedule a", "")
             .replace("add event", "")
             .replace("create calendar event", "")
             .replace("add a", "")
             .replace("make a new", "")
             .replace("make a", "")
             .replace("make an event", "")
             .replace("schedule event", "")
             .replace("schedule an event", "")
             .replace("schedule an", "")
             .replace("on my calendar", "")
             .replace("on the calendar", "")
             .replace("my calendar named", "")
             )
    
    # Remove all entity texts from the title
    if entities:
        for entity in entities:
            title = title.replace(entity['text'], '')
    
    return title.strip()


def normalize_time_format(text: str) -> str:
    """Normalize time format by replacing spaces with colons in time expressions"""
    import re
    # Replace patterns like "11 30" with "11:30"
    text = re.sub(r'(\d)\s+(\d)', r'\1:\2', text)
    # Replace 4-digit times like "1130" with "11:30"
    text = re.sub(r'\b(\d{2})(\d{2})\b', r'\1:\2', text)
    return text


def parse_datetime(text: str):
    """Parse datetime from text using timefhuman"""
    try:
        # Normalize time format (e.g., "11 30" -> "11:30")
        text = normalize_time_format(text)
        
        result = timefhuman(text)
        
        if not result:
            return None, None
        
        # Handle different output formats from timefhuman
        
        # Check for mixed format: [datetime, (datetime, datetime)]
        # e.g., "tomorrow from 11:30 to 12:30" returns [date, (start, end)]
        # Ignore the date-only part and use the tuple with actual times
        if any(isinstance(item, tuple) for item in result):
            for item in result:
                if isinstance(item, tuple):
                    return item  # Return the tuple with start/end times
        
        # Single datetime: [datetime]
        if isinstance(result[0], datetime):
            dt = result[0]
            # If time is midnight, treat as all-day event
            if dt.hour == 0 and dt.minute == 0:
                return dt.date(), dt.date() + timedelta(days=1)
            # Otherwise, default to 1 hour duration
            return dt, dt + timedelta(hours=1)
        
        # Time range: [(datetime, datetime)]
        elif isinstance(result[0], tuple):
            return result[0]
        
        # List of datetimes: [[datetime, datetime]]
        elif isinstance(result[0], list):
            # Use the first datetime
            dt = result[0][0]
            if dt.hour == 0 and dt.minute == 0:
                return dt.date(), dt.date() + timedelta(days=1)
            return dt, dt + timedelta(hours=1)
    except Exception as e:
        print(f"Error parsing datetime: {e}")
        return None, None


def format_time(dt: datetime) -> str:
    """Format datetime time, omitting minutes if they're 0"""
    if dt.minute == 0:
        return dt.strftime('%I %p').lstrip('0')
    return dt.strftime('%I:%M %p').lstrip('0')


def get_or_create_calendar(calendars: list, principal, calendar_name: str|None):
    """Find existing calendar by name or create it (only for Atlas)"""
    # Normalize 'my calendar' to 'Atlas'
    if calendar_name is None or calendar_name.lower() in ('my calendar', 'none'):
        calendar_name = 'Atlas'
    
    # Try to find exact match
    for cal in calendars:
        if cal.name == calendar_name:
            return cal
    
    # If it's the Atlas calendar, create it (only if it doesn't exist)
    if calendar_name == 'Atlas':
        print(f"Creating calendar '{calendar_name}'...")
        return principal.make_calendar(name=calendar_name)
    
    # For custom calendars, find the closest match
    calendar_names = [cal.name for cal in calendars]
    matches = get_close_matches(calendar_name, calendar_names, n=1, cutoff=0.6)
    
    if matches:
        print(f"Using closest calendar match: '{matches[0]}' (requested: '{calendar_name}')")
        for cal in calendars:
            if cal.name == matches[0]:
                return cal
    
    print(f"Error: Could not find calendar '{calendar_name}' or similar match")
    return None
