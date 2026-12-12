from .link import Link
from .auth import Auth
from .consts import PREMIUM_NHL_API_BASE_URL, STREAM_INFO_PATH
from ...common.requests import post
import json

class PremiumLinkGenerator:

    @staticmethod
    def generate_premium_link(link: Link) -> str:
        signature = Auth.get_signature()
        if not signature or signature.expired:
            return None
        if not link.premium_flavor:
            return None
        response = post(
            url='https://api.nhl24all.ir/api/v2/generate_stream_info',
            provider='nhl66_premium',
            skip_cache=True,
            headers={'Origin': 'https://nhl24all.ir', 'Accept': 'application/json'},
            json={
                'media_event_id': link.media_event_id or link.id,
                'flavor_id': link.premium_flavor,
                'token': str(signature),
            },
        )
        if response.status_code != 200:
            return None
        try:
            stream_info = json.loads(response.text)
            return stream_info['url']
        except:
            return None

    @staticmethod
    def generate_link(link: Link) -> str:
        if link is None:
            return None
        if link.url:
            return link.url
        if not link.media_event_id or not link.flavor_id:
            return None
        response = post(
            url='https://api.nhl24all.ir/api/v2/generate_stream_info',
            provider='nhl66',
            skip_cache=True,
            headers={'Origin': 'https://nhl24all.ir', 'Accept': 'application/json'},
            json={
                'media_event_id': link.media_event_id,
                'flavor_id': link.flavor_id,
            },
        )
        if response.status_code != 200:
            return None
        try:
            stream_info = json.loads(response.text)
            return stream_info.get('url') or stream_info.get('tv24all_url')
        except:
            return None