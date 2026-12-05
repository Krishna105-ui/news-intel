"""Configuration for the News Event & Coverage Intelligence engine."""

# Default event/topic to analyse (override on the command line or in the launcher)
DEFAULT_QUERY = "global tech summit"

# English-language Google News editions used to gauge REGIONAL COVERAGE spread.
# We count how much each region's edition surfaces a story — an aggregate measure
# of where the coverage is concentrated, not anything about individuals.
EDITIONS = {
    "United States":  ("en-US", "US", "US:en"),
    "United Kingdom": ("en-GB", "GB", "GB:en"),
    "India":          ("en-IN", "IN", "IN:en"),
    "Australia":      ("en-AU", "AU", "AU:en"),
    "Canada":         ("en-CA", "CA", "CA:en"),
    "Ireland":        ("en-IE", "IE", "IE:en"),
    "Singapore":      ("en-SG", "SG", "SG:en"),
    "South Africa":   ("en-ZA", "ZA", "ZA:en"),
}

N_THEMES = 6          # target number of coverage themes to discover
MAX_PER_EDITION = 100  # Google News RSS returns up to ~100 items per query
CACHE_DIR = "data"
ARTIFACT_DIR = "artifacts"
