"""A resolution rating: the customer's 1 to 5 on how their complaint was resolved (FR-32).

Sprint 1 (account management): only the limits, which the table definition reads (the schema stays whole).
The rating and its rules return with the rating of resolutions (Sprint 6).
"""

MINIMUM_RESOLUTION_RATING = 1
MAXIMUM_RESOLUTION_RATING = 5
MAXIMUM_RATING_COMMENT_LENGTH = 1000  # the request DTO and the column both use this value
