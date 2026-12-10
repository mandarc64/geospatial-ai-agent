"""Deterministic boundaries for the two supported airport-search intents."""
import re
from spatial_tools import resolve

CITIES = ('sacramento', 'san francisco', 'los angeles')
WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
         'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
WORDS.update({'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,
              'fifteen':15,'sixteen':16,'seventeen':17,'eighteen':18,'nineteen':19,
              'twenty':20,'thirty':30,'forty':40,'fifty':50,'sixty':60,
              'seventy':70,'eighty':80,'ninety':90})
NUMBER = (r'(?:-?\d+(?:\.\d+)?|one hundred|'
          r'(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)'
          r'(?:[- ](?:one|two|three|four|five|six|seven|eight|nine))?|'
          + '|'.join(sorted(WORDS,key=len,reverse=True)) + ')')

def parse_count(token):
    if token == 'one hundred':
        return 100
    if re.fullmatch(r'-?\d+',token):
        return int(token)
    if all(word in WORDS for word in re.split(r'[- ]',token)):
        return sum(WORDS[word] for word in re.split(r'[- ]',token))
    raise ValueError('Use a whole number from 1 to 100 for the result count.')

def constraints(question: str) -> dict:
    text = question.strip().lower()
    if (not re.search(r'\bairports?\b', text) or
        re.search(r'\b(delete|drop|truncate|alter|insert|update|execute|sql|ignore)\b', text)):
        raise ValueError('Ask for one airport search; database commands are unsupported.')
    places = [city for city in CITIES if re.search(r'\b' + city + r'\b', text)]
    coords = re.findall(r'(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)', text)
    places.extend(f'{lat},{lon}' for lat, lon in coords)
    if len(places) != 1:
        raise ValueError('Use exactly one of Sacramento, San Francisco, Los Angeles, or latitude,longitude.')
    location = places[0]
    resolve(location)
    distances = re.findall(r'(?<![\w.])(-?\d+(?:\.\d+)?)\s*(kilometers?|kilometres?|kms?|miles?|mi)\b', text)
    nearest = re.search(r'\b(nearest|closest)\b', text)
    if nearest and distances:
        raise ValueError('Use either a radius search or a nearest-airport search in one question.')
    if nearest:
        match = re.search(r'(?<![\w.])(' + NUMBER + r')\s+(?:nearest|closest)\b', text)
        if not match:
            match = re.search(r'\b(?:nearest|closest)\s+(' + NUMBER + r')\b', text)
        token = match.group(1) if match else '5'
        limit = parse_count(token)
        if not 1 <= limit <= 100:
            raise ValueError('Request between 1 and 100 nearest airports.')
        return {'tool': 'nearest_airports', 'location': location, 'limit': limit}
    if len(distances) != 1 or not re.search(r'\b(within|radius)\b', text):
        raise ValueError('Specify a radius with km or miles, or ask for the nearest airports.')
    number, unit = distances[0]
    value = float(number)
    radius = value * 1.609344 if unit.startswith('mi') else value
    if not 0 < radius <= 500:
        raise ValueError('The search radius must be greater than 0 and no more than 500 km.')
    return {'tool': 'airports_within_radius', 'location': location,
            'radius_km': radius, 'limit': 100,
            'input_distance': f'{number} {unit}'}
