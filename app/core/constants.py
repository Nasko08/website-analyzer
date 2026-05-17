API_V1_PREFIX = "/api/v1"

# Auth
TOKEN_TYPE = "bearer"
AUTH_HEADER_PREFIX = "Bearer"

# Pagination
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# HTTP status messages
HTTP_429_DETAIL = "Rate limit exceeded. Please slow down your requests."

# Scraper
USER_AGENT = (
    "Mozilla/5.0 (compatible; WebsiteAnalyzerBot/1.0; +https://github.com/website-analyzer)"
)

# Tech-stack pattern categories
TECH_CATEGORY_FRONTEND = "Frontend Framework"
TECH_CATEGORY_CMS = "CMS"
TECH_CATEGORY_ANALYTICS = "Analytics"
TECH_CATEGORY_CDN = "CDN"
TECH_CATEGORY_CSS = "CSS Framework"
TECH_CATEGORY_ECOMMERCE = "E-Commerce"
TECH_CATEGORY_HOSTING = "Hosting"

# OpenAI prompts
SUMMARY_SYSTEM_PROMPT = (
    "You are a concise business analyst. Given website content, write a 2-3 sentence "
    "company description covering what the company does, who they serve, and their value "
    "proposition. Be factual, professional, and specific."
)

OUTREACH_SYSTEM_PROMPT = (
    "You are an expert B2B sales copywriter. Given information about a company, "
    "generate 3 personalized outreach angles. Each angle should be a single, actionable "
    "sentence that a salesperson could use as an email hook. Be specific, not generic."
)
