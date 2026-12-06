import os
from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()




class Config:
    API_ID = int(os.environ.get("API_ID", "12345")) # Get from my.telegram.org
    API_HASH = os.environ.get("API_HASH", "YOUR_API_HASH")
    BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN")
    
    # MongoDB Connection URL (Get from MongoDB Atlas)
    MONGO_URL = os.environ.get("MONGO_URL", "mongodb+srv://...")   
    DB_NAME = "GroupSchedulerBot" # Database name 

    SPOTIPY_CLIENT_ID = os.environ.get("SPOTIPY_CLIENT_ID", "your_client_id_here")
    SPOTIPY_CLIENT_SECRET = os.environ.get("SPOTIPY_CLIENT_SECRET", "your_client_secret_here")
    SPOTIFY_REDIRECT_URI = os.environ.get("SPOTIFY_REDIRECT_URI")

    # Bot Owner / Admin User IDs (Comma-separated)
    SUDO_USERS = [int(x) for x in os.getenv("SUDO_USERS", "784589736").split(",") if x.strip()]
    FFMPEG_LOCATION = "/usr/local/bin"
    LOG_CHANNEL = int(os.getenv("LOG_CHANNEL", "-1001997285269")) # Your log channel ID
    
    ADMIN_ID = 784589736 # Your Telegram ID (to prevent abuse)
    DEFAULT_INTERVAL = 3600 # Default interval in seconds (3 hours =
    # Viral threshold: 1.5 = 50% higher than average
    VIRAL_THRESHOLD = 1.5 
    # Polling interval in seconds (e.g., check feeds every 5 minutes
    UPDATE_INTERVAL = 300 
    # Directory to temporarily store downloads
    DOWNLOAD_DIR = "downloads"

    #API'
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    GOFILE_API_TOKEN = os.getenv("GOFILE_API_TOKEN")

    APY_HUB_TOKEN = os.getenv("APY_HUB_TOKEN")
    #https://api.t.ly
    TLY_TOKEN = os.getenv("TLY_TOKEN")

    # Official DeepSeek Configuration
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    DEEPSEEK_BASE_URL = "https://api.deepseek.com"
    
    BITLY_CLIENT_ID = os.getenv("BITLY_CLIENT_ID")
    BITLY_CLIENT_SECRET = os.getenv("BITLY_CLIENT_SECRET")

    BLY_API_KEY = os.getenv("BLY_API_KEY")
    
    #https://spoo.me
    SPOO_API_KEY = os.getenv("SPOO_API_KEY")
    #https://www.freecustom.email/api/dashboard?tab=keys
    FCE_API_KEY = os.getenv("FCE_API_KEY")
    
    BRAWLSTARS_API_KEY = os.getenv("BRAWLSTARS_API_KEY")
    
    #https://app.linklyhq.com/api/v1/link
    LINKLY_API_KEY = os.getenv("LINKLY_API_KEY")
    LINKLY_WORKSPACE_ID = 10
    #https://apitemplate.io/
    APITEMPLATE_API_KEY = os.getenv("APITEMPLATE_API_KEY")
    #https://cheetaho.com/docs/getting-started/
    CHEETAHO_API_KEY = os.getenv("CHEETAHO_API_KEY")

    UNPROFANE_API_KEY = os.getenv("UNPROFANE_API_KEY")

    ADELI_API_KEY = os.getenv("ADELI_API_KEY")
    
    CAT_API_KEY = os.getenv("CAT_API_KEY")
    
    FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY")
    FOOTBALL_DATA_BASE_URL = "https://api.football-data.org/v4"
    
    IMGBB_API_KEY = os.getenv("IMGBB_API_KEY")
    
# Free Tier Covered Competitions (Codes & Names)
    COMPETITIONS = {
        "PL": "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League",
        "PD": "🇪🇸 La Liga",
        "SA": "🇮🇹 Serie A",
        "BL1": "🇩🇪 Bundesliga",
        "FL1": "🇫🇷 Ligue 1",
        "CL": "🇪🇺 UEFA Champions League",
        "ELC": "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship",
        "DED": "🇳🇱 Eredivisie",
        "PPL": "🇵🇹 Primeira Liga",
        "BSA": "🇧🇷 Brasileirão Série A",
        "EC": "🇪🇺 European Championship",
        "WC": "🏆 FIFA World Cup"
    }
    
    #2
    API_FOOTBALL_KEY = os.environ.get("API_FOOTBALL_KEY")
    API_FOOTBALL_HOST = "v3.football.api-sports.io"
    #3
    # Highlightly API Configuration
    HIGHLIGHTLY_API_KEY = os.getenv("HIGHLIGHTLY_API_KEY", "YOUR_HIGHLIGHTLY_KEY")
    HIGHLIGHTLY_BASE_URL = "https://api.highlightly.net/v1" # Standardized endpoint base

    # Get this from https://developer.pubg.com/
    PUBG_API_KEY = os.getenv("PUBG_API_KEY")
    
    ANILIST_CLIENT_ID = os.getenv("ANILIST_CLIENT_ID")
    ANILIST_CLIENT_SECRET = os.getenv("ANILIST_CLIENT_SECRET")
    GRAPHQL_URL = "https://graphql.anilist.co"
    OAUTH_URL = "https://anilist.co/api/v2/oauth/token"
    
    # Supported Sports List
    SPORTS = [
         "football", "basketball", "american-football", "hockey", 
         "baseball", "cricket", "rugby", "volleyball", "handball"
    ]   
    # Ensure download directory exists
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)


    
        
