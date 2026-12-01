SESSION_COOKIE = "recall_token"
OAUTH_STATE_COOKIE = "oauth_state"
OAUTH_INTENT_COOKIE = "oauth_intent"

OAUTH_COOKIE_MAX_AGE_SECONDS = 600  # the sign-in round trip must finish within 10 minutes
SECONDS_PER_DAY = 86_400

# Where the browser lands after Google sends it back (a frontend route).
FRONTEND_AFTER_LOGIN_PATH = "/auth/callback"
FRONTEND_AFTER_CONNECT_PATH = "/chat?connected=1"

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"

GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
]
