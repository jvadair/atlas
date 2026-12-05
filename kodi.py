import time
from dataclasses import dataclass
from typing import Optional, List, Tuple, Dict, Any
import requests
from requests.exceptions import RequestException, ConnectionError, Timeout
from config import config


@dataclass
class KodiConfig:
    """Configuration for Kodi JSON-RPC connection."""
    host: str
    port: int
    username: str
    password: str
    
    @property
    def url(self) -> str:
        """Get the full JSON-RPC URL."""
        return f"http://{self.host}:{self.port}/jsonrpc"


class KodiError(Exception):
    """Base exception for Kodi-related errors."""
    pass


class KodiConnectionError(KodiError):
    """Raised when connection to Kodi fails."""
    pass


class KodiAPIError(KodiError):
    """Raised when Kodi API returns an error."""
    pass


@dataclass
class MediaItem:
    """Base class for media items from Kodi."""
    id: int
    title: str
    year: Optional[int] = None
    file: Optional[str] = None


@dataclass
class Movie(MediaItem):
    """Represents a movie from Kodi."""
    pass


@dataclass
class Show(MediaItem):
    """Represents a TV show from Kodi."""
    pass


class KodiClient:
    """Client for interacting with Kodi's JSON-RPC API."""
    
    def __init__(self, config: KodiConfig, max_retries: int = 3, retry_delay: float = 1.0):
        """Initialize the Kodi client.
        
        Args:
            config: Kodi configuration.
            max_retries: Maximum number of retry attempts for failed requests.
            retry_delay: Initial delay between retries in seconds (exponential backoff).
        """
        self.config = config
        self._session = requests.Session()
        self.max_retries = max_retries
        self.retry_delay = retry_delay
    
    def _make_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make a JSON-RPC request to Kodi with retry logic.
        
        Args:
            method: The JSON-RPC method name.
            params: Optional parameters for the method.
            
        Returns:
            The result from the JSON-RPC response.
            
        Raises:
            KodiConnectionError: If the request fails after all retries.
            KodiAPIError: If the API returns an error.
        """
        data = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "id": 1
        }
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                response = self._session.post(
                    self.config.url,
                    auth=(self.config.username, self.config.password),
                    headers={"Content-Type": "application/json"},
                    json=data,
                    timeout=10
                )
                response.raise_for_status()
                
                result = response.json()
                
                if "error" in result:
                    raise KodiAPIError(f"Kodi API error: {result['error']}")
                
                return result.get("result", {})
                
            except (ConnectionError, Timeout) as e:
                last_exception = e
                if attempt < self.max_retries:
                    # Recreate session on connection errors
                    self._session.close()
                    self._session = requests.Session()
                    
                    # Exponential backoff
                    delay = self.retry_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                raise KodiConnectionError(
                    f"Failed to connect to Kodi after {self.max_retries} retries: {e}"
                ) from e
                
            except RequestException as e:
                # Non-connection-related errors, don't retry
                raise KodiConnectionError(f"Failed to connect to Kodi: {e}") from e
        
        # This should never be reached, but just in case
        raise KodiConnectionError(
            f"Failed to connect to Kodi after {self.max_retries} retries"
        ) from last_exception
    
    def search_movies(self, query: str) -> List[Movie]:
        """Search for movies by title.
        
        Args:
            query: The search query string.
            
        Returns:
            List of matching Movie objects.
        """
        params = {
            "filter": {
                "field": "title",
                "operator": "contains",
                "value": query
            },
            "properties": ["title", "year", "file"]
        }
        
        result = self._make_request("VideoLibrary.GetMovies", params)
        movies = result.get("movies", [])
        
        return [
            Movie(
                id=movie["movieid"],
                title=movie["label"],
                year=movie.get("year"),
                file=movie.get("file")
            )
            for movie in movies
        ]
    
    def search_shows(self, query: str) -> List[Show]:
        """Search for TV shows by title.
        
        Args:
            query: The search query string.
            
        Returns:
            List of matching Show objects.
        """
        params = {
            "filter": {
                "field": "title",
                "operator": "contains",
                "value": query
            },
            "properties": ["title", "year", "file"]
        }
        
        result = self._make_request("VideoLibrary.GetTVShows", params)
        shows = result.get("tvshows", [])
        
        return [
            Show(
                id=show["tvshowid"],
                title=show["label"],
                year=show.get("year"),
                file=show.get("file")
            )
            for show in shows
        ]
    
    def search_all(self, query: str) -> Dict[str, Any]:
        """Search for both movies and TV shows.
        
        Args:
            query: The search query string.
            
        Returns:
            Dictionary with 'movies' and 'shows' keys containing lists of Movie and Show objects.
        """
        return {
            "movies": self.search_movies(query),
            "shows": self.search_shows(query)
        }
    
    def play(self, item: MediaItem, season: int = 1, episode: int = 1) -> None:
        """Play a media item on Kodi.
        
        Args:
            item: The MediaItem (Movie or Show) to play.
            season: The season number for shows (defaults to 1). Ignored for movies.
            episode: The episode number to play for shows (defaults to 1). Ignored for movies.
            
        Raises:
            KodiAPIError: If playback fails.
            ValueError: If the season or episode is not found for a show.
        """
        if isinstance(item, Movie):
            # Play movie directly
            params = {
                "item": {
                    "movieid": item.id
                }
            }
            self._make_request("Player.Open", params)
        elif isinstance(item, Show):
            # Get episodes for the show
            episodes_params = {
                "tvshowid": item.id,
                "properties": ["episode", "season", "title"]
            }
            result = self._make_request("VideoLibrary.GetEpisodes", episodes_params)
            episodes = result.get("episodes", [])
            
            if not episodes:
                raise ValueError(f"No episodes found for show: {item.title}")
            
            # Filter by season
            season_episodes = [ep for ep in episodes if ep.get("season") == season]
            if not season_episodes:
                available_seasons = sorted(set(ep.get("season") for ep in episodes))
                raise ValueError(
                    f"Season {season} not found for show: {item.title}. "
                    f"Available seasons: {available_seasons}"
                )
            episodes = season_episodes
            
            # Find the requested episode (1-indexed)
            if episode < 1 or episode > len(episodes):
                raise ValueError(
                    f"Episode {episode} not found. "
                    f"Season {season} has {len(episodes)} episodes."
                )
            
            episode_to_play = episodes[episode - 1]
            
            # Play the specific episode
            play_params = {
                "item": {
                    "episodeid": episode_to_play["episodeid"]
                }
            }
            self._make_request("Player.Open", play_params)
        else:
            raise TypeError(f"Unsupported media item type: {type(item)}")
    
    def close(self) -> None:
        """Close the session."""
        if self._session:
            self._session.close()
            self._session = None
    
    def reconnect(self) -> None:
        """Force reconnection by recreating the session."""
        if self._session:
            self._session.close()
        self._session = requests.Session()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


kodi_config = KodiConfig(
    host=config.kodi.host(),
    port=config.kodi.port(),
    username=config.kodi.username(),
    password=config.kodi.password()
)

if __name__ == "__main__":
    # Example usage with the new client
    with KodiClient(kodi_config) as client:
        media_found = client.search_all("naked gun")
        media_found = media_found['movies'] + media_found['shows']
        if media_found:
            print(*[media.title + " from " + str(media.year) for media in media_found], sep="\n")
        # if shows:
        #     show = shows[0]
        #     print(f"Playing: {show.title} Season 7 Episode 21")
        #     # client.play(show, season=7, episode=22)
        else:
            print("Nothing found")