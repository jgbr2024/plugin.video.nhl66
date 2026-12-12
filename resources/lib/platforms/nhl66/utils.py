from codequick import Script
from .consts import API_BASE_URL, STATESHOT_PATH
from ...common.requests import get
import json
import re


def _get_embedded_stateshot(skip_cache):
    response = get(url='https://nhl24all.ir/', provider='nhl66', skip_cache=skip_cache)
    response.raise_for_status()
    match = re.search(r'\bvar\s+stateshot\s*=\s*(\{.*?\});', response.text, re.DOTALL)
    if not match:
        Script.log('NHL24 All website does not contain an embedded stateshot.', lvl=Script.WARNING)
        return None
    return _normalize_stateshot(json.loads(match.group(1)))


def _normalize_stateshot(stateshot):
    if not isinstance(stateshot, dict) or 'media_events' not in stateshot:
        return stateshot

    teams = {team['id']: team.get('abbreviation') for team in stateshot.get('teams', []) if isinstance(team, dict)}
    media_events = stateshot.get('media_events', [])
    flavors = stateshot.get('flavors', [])

    normalized_games = []
    for game in stateshot.get('games', []):
        if not isinstance(game, dict):
            continue
        away_id = game.get('away_team_id')
        home_id = game.get('home_team_id')
        media_ids = [media['id'] for media in media_events if media.get('game_id') == game.get('id') and media.get('status') != 'S']
        normalized_games.append({
            'id': game.get('id'),
            'start_datetime': game.get('start_datetime') or game.get('datetime'),
            'away_abr': teams.get(away_id),
            'home_abr': teams.get(home_id),
            'status': {'S': 'P', 'I': 'I', 'L': 'I', 'F': 'F'}.get(game.get('status'), 'P'),
            'winner': {'A': 'A', 'H': 'H'}.get(game.get('winner')),
            'content_id_list': [str(media_id) for media_id in media_ids],
        })

    normalized_links = []
    for media in media_events:
        media_id = media.get('id')
        game_id = media.get('game_id')
        if media_id is None or media.get('status') == 'S':
            continue
        applicable = [flavor for flavor in flavors if media_id in flavor.get('media_event_ids', [])]
        free_flavor = next((flavor['id'] for flavor in applicable if flavor.get('entitlements') is None), None)
        premium_flavors = [
            {'unique_id': flavor['id']}
            for flavor in applicable
            if flavor.get('entitlements') is not None and str(flavor.get('id', '')).startswith('premium.')
        ]
        normalized_links.append({
            'id': media_id,
            'content_id': f'{game_id}|{media_id}|{media.get("provider", "")}|{media.get("title", "")}',
            'event_datetime': media.get('datetime'),
            'provider': media.get('provider', ''),
            'url': None,
            'status': {'P': 'P', 'L': 'L', 'I': 'I', 'F': 'R', 'M': 'M', 'E': 'E', 'S': 'P'}.get(media.get('status'), 'P'),
            'flavors': premium_flavors,
            'flavor_id': free_flavor,
            'media_event_id': media_id,
        })

    return {'games': normalized_games, 'links': normalized_links}

def get_stateshot(skip_cache: bool = False):
    Script.log('Getting NHL66 stateshot...', lvl = Script.DEBUG)
    try:
        response = get(url=API_BASE_URL+STATESHOT_PATH, provider='nhl66', skip_cache=skip_cache)
        response.raise_for_status()
        stateshot = json.loads(response.text)
        stateshot = _normalize_stateshot(stateshot)
    except (TypeError, ValueError, json.JSONDecodeError):
        stateshot = _get_embedded_stateshot(skip_cache)
    except Exception as e:
        Script.log(f'NHL24 All stateshot API unavailable: {str(e)}', lvl=Script.WARNING)
        stateshot = _get_embedded_stateshot(skip_cache)

    if stateshot is None:
        try:
            stateshot = _get_embedded_stateshot(skip_cache)
        except Exception as e:
            Script.log(f'NHL24 All website stateshot unavailable: {str(e)}', lvl=Script.ERROR)
            return {'games': [], 'links': []}

    if not isinstance(stateshot, dict):
        Script.log('NHL24 All returned an unexpected stateshot payload.', lvl=Script.ERROR)
        return {'games': [], 'links': []}

    if not isinstance(stateshot.get('games'), list):
        Script.log('NHL24 All stateshot has an invalid games list.', lvl=Script.WARNING)
        stateshot['games'] = []
    if not isinstance(stateshot.get('links'), list):
        Script.log('NHL24 All stateshot has an invalid links list.', lvl=Script.WARNING)
        stateshot['links'] = []
    return stateshot