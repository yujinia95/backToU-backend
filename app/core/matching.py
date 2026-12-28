import re

CATEGORY_MAX_POINTS = 30
LOCATION_MAX_POINTS = 20
COLOR_MAX_POINTS = 20
DATE_MAX_DAYS = 14
DATE_MAX_POINTS = 15
BRAND_MAX_POINTS = 10
KEYWORD_MAX_POINTS = 5

# Highest score for two posts whose locations share no word. Kept just under the
# frontend's "Strong match" line (70), so they are still suggested, but not as strong.
MAX_SCORE_WITHOUT_SHARED_LOCATION = 69

# Words that say nothing about what an item is or where it was.
FILLER_WORDS = frozenset({
    "a", "an", "and", "at", "behind", "beside", "between", "by", "close",
    "found", "from", "i", "in", "inside", "is", "it", "lost", "my", "near",
    "nearby", "next", "of", "on", "or", "outside", "the", "to", "was", "with",
})

# Different spellings of the same word.
SPELLINGS = {"gray": "grey"}

TITLE_WEIGHT = 0.7  # 나머지 0.3은 description


def overlap_ratio(textA: str, textB: str) -> float:
    wordsA = set(preprocessor(textA))
    wordsB = set(preprocessor(textB))
    if not wordsA or not wordsB:
        return 0
    return len(wordsA & wordsB) / min(len(wordsA), len(wordsB))

def preprocessor(string) -> list[str]:
    """Split text into comparable words, without filler words."""
    # Drop apostrophes first so "Levi's" is one word, the same as "Levis".
    text = re.sub(r"['\u2018\u2019]", "", string.lower())
    words = [SPELLINGS.get(word, word) for word in re.findall(r"[a-z0-9]+", text)]
    return [word for word in words if word not in FILLER_WORDS]

def normalize_color(color: str) -> str:
    """Lowercase a color and settle its spelling, so "Dark Gray" equals "dark grey"."""
    return " ".join(SPELLINGS.get(word, word) for word in color.lower().split())

def naming_words(post) -> set[str]:
    """Return the title words that say what the item is, leaving out its colors and brand."""
    describing = set(preprocessor(" ".join(post["colors"]) + " " + (post["brand"] or "")))
    return set(preprocessor(post["title"])) - describing


class MatchScore:
    def is_comparable(self, item, candidate) -> bool:
        """Whether two posts could be the same thing at all.

        People may file the same item under different categories, so a different
        category is allowed when both titles name the same thing.
        """
        if item["category"].lower() == candidate["category"].lower():
            return True
        return bool(naming_words(item) & naming_words(candidate))

    def score_total(self, item, candidate) -> tuple[int, list[str]]:
        rules = [
            ("category", self.score_category, CATEGORY_MAX_POINTS),
            ("color", self.score_colors, COLOR_MAX_POINTS),
            ("location", self.score_location, LOCATION_MAX_POINTS),
            ("date", self.score_date, DATE_MAX_POINTS),
            ("brand", self.score_brand, BRAND_MAX_POINTS),
            (None, self.score_keywords, KEYWORD_MAX_POINTS),
        ]

        total = 0       # Points this pair actually earned
        possible = 0    # Max points this pair could have earned 
        reasons = []
        shares_location = False
        for code, rule, max_points in rules:
            points = rule(item, candidate)
            
            # Skip rules that can't be judged (e.g. a missing brand)
            if points is None:
                continue

            total += points
            possible += max_points
            if code == "location" and points > 0:
                shares_location = True
            if points > 0 and code is not None:
                reasons.append(code)
        # Rescale to 100 so missing optional info doesn't lower the score
        score = round(total / possible * 100)
        if not shares_location:
            score = min(score, MAX_SCORE_WITHOUT_SHARED_LOCATION)
        return score, reasons
    
    def score_category(self, item, candidate) -> float:
        if item["category"].lower() == candidate["category"].lower():
            return CATEGORY_MAX_POINTS
        return 0
    
    def score_colors(self, item, candidate) -> float:
        colorsA = set([normalize_color(c) for c in item["colors"]])
        colorsB = set([normalize_color(c) for c in candidate["colors"]])
        common = colorsA & colorsB
        numbers = colorsA | colorsB
        
        if len(numbers) == 0: return 0
        return (len(common) / len(numbers)) * COLOR_MAX_POINTS  
        
    def score_location(self, item, candidate) -> float:
        return overlap_ratio(item["location"], candidate["location"]) * LOCATION_MAX_POINTS
        
    def score_date(self, item, candidate) -> float:
        """Score how close the two date ranges are.

        Overlapping ranges get full points. Otherwise the score drops with
        the number of days between the ranges, down to 0 at DATE_MAX_DAYS.
        """
        start_a, end_a = self.date_range(item)
        start_b, end_b = self.date_range(candidate)
        # Days between the two ranges. 0 when they overlap.
        gap = max(0, (start_b - end_a).days, (start_a - end_b).days)
        return max(0, 1 - gap / DATE_MAX_DAYS) * DATE_MAX_POINTS

    @staticmethod
    def date_range(post) -> tuple:
        """Return (start, end) of a post's dates. Without end_date, it is a single day."""
        return post["date"], post.get("end_date") or post["date"]
        
    def score_brand(self, item, candidate) -> float | None:
        if (item["brand"] is None or candidate["brand"] is None): return None
        if (item["brand"].lower() == candidate["brand"].lower()): return BRAND_MAX_POINTS
        return 0


    def score_keywords(self, item, candidate) -> float:
        """Score how many words the two posts share in their title and description.

        Title counts for 70% and description for 30%.
        If either post has no description, the title counts for 100%
        """
        title_ratio = overlap_ratio(item["title"], candidate["title"])

        # If either post has no description, judge by the title alone (full weight)
        if not item["description"] or not candidate["description"]:
            return title_ratio * KEYWORD_MAX_POINTS

        desc_ratio = overlap_ratio(item["description"], candidate["description"])
        ratio = TITLE_WEIGHT * title_ratio + (1 - TITLE_WEIGHT) * desc_ratio
        return ratio * KEYWORD_MAX_POINTS
        
        
