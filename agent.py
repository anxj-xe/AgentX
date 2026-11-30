"""Anticipatory Commerce agent (Techfest IIT Bombay 2026-27, Challenge 1).

Streams shopper requests one word at a time, maintains an incremental
filter state with mid-request correction, negation, price-range, and
English/Hinglish normalization, enforces a tunable early-search budget,
and commits early only when a product is uniquely identified and stable.
"""
from difflib import SequenceMatcher
import re
from search import load_catalogue


# --- General lexical mappings (English + Hindi-English code-mixed) ---

CATEGORY_SYNONYMS = {
    # Multi-word first (longest match wins)
    "running sneakers": "running shoes",
    "running sneaker": "running shoes",
    "running shoes": "running shoes",
    "running shoe": "running shoes",
    "jogging shoes": "running shoes",
    "jogging shoe": "running shoes",
    "sports shoes": "running shoes",
    "sports shoe": "running shoes",
    "athletic shoes": "running shoes",
    "casual sneakers": "sneakers",
    "casual sneaker": "sneakers",
    "casual shoes": "sneakers",
    "casual shoe": "sneakers",
    "hooded sweatshirt": "hoodies",
    "hooded sweatshirts": "hoodies",
    "track pants": "track pants",
    "track pant": "track pants",
    "pair of jeans": "jeans",
    "wrist watch": "watches",
    "wrist watches": "watches",
    "t shirt": "t-shirts",
    "t shirts": "t-shirts",
    "t-shirt": "t-shirts",
    "t-shirts": "t-shirts",
    "bag pack": "backpacks",
    "bag packs": "backpacks",
    "casual shirt": "shirts",
    "casual shirts": "shirts",
    "formal shirt": "shirts",
    "formal shirts": "shirts",
    "flip flops": "sandals",
    "card holder": "wallets",
    "baseball cap": "caps",
    # Single-word
    "backpacks": "backpacks",
    "backpack": "backpacks",
    "bagpack": "backpacks",
    "rucksack": "backpacks",
    "rucksacks": "backpacks",
    "daypack": "backpacks",
    "daypacks": "backpacks",
    "caps": "caps",
    "cap": "caps",
    "hat": "caps",
    "hats": "caps",
    "topi": "caps",
    "dresses": "dresses",
    "dress": "dresses",
    "gown": "dresses",
    "frock": "dresses",
    "headphones": "headphones",
    "headphone": "headphones",
    "headset": "headphones",
    "headsets": "headphones",
    "earphones": "headphones",
    "earphone": "headphones",
    "earbuds": "headphones",
    "earbud": "headphones",
    "hoodies": "hoodies",
    "hoodie": "hoodies",
    "sweatshirt": "hoodies",
    "sweatshirts": "hoodies",
    "jackets": "jackets",
    "jacket": "jackets",
    "bomber": "jackets",
    "windcheater": "jackets",
    "jeans": "jeans",
    "denim": "jeans",
    "denims": "jeans",
    "kurtas": "kurtas",
    "kurta": "kurtas",
    "kurti": "kurtas",
    "runners": "running shoes",
    "runner": "running shoes",
    "sandals": "sandals",
    "sandal": "sandals",
    "slides": "sandals",
    "slide": "sandals",
    "floaters": "sandals",
    "floater": "sandals",
    "slippers": "sandals",
    "slipper": "sandals",
    "chappal": "sandals",
    "chappals": "sandals",
    "shirts": "shirts",
    "shirt": "shirts",
    "sneakers": "sneakers",
    "sneaker": "sneakers",
    "trainers": "sneakers",
    "tshirt": "t-shirts",
    "tshirts": "t-shirts",
    "tee": "t-shirts",
    "tees": "t-shirts",
    "polo": "t-shirts",
    "trackpants": "track pants",
    "trackpant": "track pants",
    "joggers": "track pants",
    "jogger": "track pants",
    "sweatpants": "track pants",
    "sweatpant": "track pants",
    "lowers": "track pants",
    "lower": "track pants",
    "wallets": "wallets",
    "wallet": "wallets",
    "cardholder": "wallets",
    "batua": "wallets",
    "purse": "wallets",
    "watches": "watches",
    "watch": "watches",
    "wristwatch": "watches",
    "wristwatches": "watches",
    "timepiece": "watches",
    "ghadi": "watches",
}

COLOUR_SYNONYMS = {
    "navy blue": "navy",
    "dark blue": "navy",
    "olive green": "olive",
    "sky blue": "blue",
    "light blue": "blue",
    "off white": "white",
    "beige": "beige",
    "cream": "beige",
    "khaki": "beige",
    "ivory": "beige",
    "oatmeal": "beige",
    "black": "black",
    "kaala": "black",
    "kala": "black",
    "kaali": "black",
    "kaale": "black",
    "blue": "blue",
    "neela": "blue",
    "nila": "blue",
    "neeli": "blue",
    "brown": "brown",
    "bhura": "brown",
    "bhoora": "brown",
    "bhuri": "brown",
    "chocolate": "brown",
    "coffee": "brown",
    "gold": "gold",
    "golden": "gold",
    "sunehra": "gold",
    "green": "green",
    "hara": "green",
    "hari": "green",
    "grey": "grey",
    "gray": "grey",
    "charcoal": "grey",
    "slate": "grey",
    "ash": "grey",
    "maroon": "maroon",
    "burgundy": "maroon",
    "wine": "maroon",
    "navy": "navy",
    "olive": "olive",
    "pink": "pink",
    "gulabi": "pink",
    "magenta": "pink",
    "rose": "pink",
    "red": "red",
    "laal": "red",
    "lal": "red",
    "crimson": "red",
    "scarlet": "red",
    "silver": "silver",
    "chandi": "silver",
    "tan": "tan",
    "camel": "tan",
    "white": "white",
    "safed": "white",
    "yellow": "yellow",
    "peela": "yellow",
    "pila": "yellow",
    "peeli": "yellow",
    "mustard": "yellow",
}

SIZE_MULTI_WORD = {
    "extra small": "XS",
    "x small": "XS",
    "extra large": "XL",
    "x large": "XL",
    "double xl": "XXL",
    "extra extra large": "XXL",
    "2 xl": "XXL",
}

SIZE_SINGLE_WORD = {
    "xs": "XS",
    "s": "S",
    "small": "S",
    "m": "M",
    "medium": "M",
    "med": "M",
    "l": "L",
    "large": "L",
    "xl": "XL",
    "xxl": "XXL",
    "2xl": "XXL",
}

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "ek": 1, "do": 2, "teen": 3, "chaar": 4, "char": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "che": 6, "chhah": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15,
    "solah": 16, "satrah": 17, "atharah": 18, "unnees": 19,
    "bees": 20, "pachees": 25, "atthais": 28, "tees": 30, "battis": 32,
    "chauntis": 34, "chhattees": 36, "chalees": 40, "pachas": 50,
    "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
}

HUNDRED_WORDS = {"hundred", "sau"}
THOUSAND_WORDS = {"thousand", "hazaar", "hazar", "k"}
FRAC_PREFIX_OFFSETS = {"saadhe": 0.5, "sadhe": 0.5, "sawa": 0.25, "paune": -0.25}
DIRECT_FRAC_WORDS = {"dedh": 1.5, "dhai": 2.5}

PRICE_MAX_PREFIX_CUES = {
    "under", "below", "within", "max", "budget", "rs", "rs.", "around",
    "less", "than", "more", "to", "up", "upto",
}
PRICE_MIN_PREFIX_CUES = {"above", "over", "min", "minimum", "exceeding", "beyond", "between"}
PRICE_PREFIX_CUES = PRICE_MAX_PREFIX_CUES | PRICE_MIN_PREFIX_CUES
PRICE_POSTFIX_CUES = {"tak", "andar", "kam", "rupees", "rupaye", "inr"}
SIZE_CUES = {"size", "uk", "waist", "number"}

ANY_FIELD_RESET = {
    "brand": ("brand",),
    "colour": ("colour",),
    "color": ("colour",),
    "size": ("size",),
    "budget": ("max_price", "min_price"),
    "price": ("max_price", "min_price"),
}

CORRECTION_WORDS = {
    "oops", "sorry", "wait", "no", "actually", "nahi", "matlab",
    "mean", "meant", "change", "rather", "instead",
}
PENDING_MODIFIERS = (
    CORRECTION_WORDS
    | PRICE_PREFIX_CUES
    | SIZE_CUES
    | set(NUMBER_WORDS)
    | HUNDRED_WORDS
    | THOUSAND_WORDS
    | set(FRAC_PREFIX_OFFSETS)
    | set(DIRECT_FRAC_WORDS)
    | {"make", "that", "it", "i", "any", "extra", "double", "navy", "olive", "running",
       "jogging", "casual", "track", "hooded", "wrist", "bag", "pair", "of",
       "not", "or", "by", "from", "only", "in", "ke", "se", "aur", "ek", "oh", "and"}
)
CLOSING_CUES = {
    "for", "if", "nothing", "need", "as", "please", "thanks", "thank",
    "chahiye", "milega", "hai", "kya", "office", "gym", "wedding", "gift",
    "brother", "dad", "flashy", "week", "dikhao", "na", "fine",
}

# Common non-attribute English/Hinglish words excluded from typo fuzzy matching
NON_ATTRIBUTE_WORDS = {
    "have", "want", "need", "show", "find", "look", "looking", "like", "just",
    "very", "good", "best", "nice", "only", "with", "from", "this", "that",
    "they", "them", "what", "when", "where", "which", "will", "would", "could",
    "should", "please", "thanks", "thank", "sorry", "actually", "really", "maybe",
    "around", "about", "under", "below", "above", "within", "between", "more",
    "less", "than", "make", "mean", "meant", "wait", "oops", "short", "long",
    "light", "dark", "heavy", "soft", "hard", "work", "office", "gift", "wedding",
    "brother", "sister", "father", "mother", "friend", "week", "today", "flashy",
    "nothing", "thing", "fine", "size", "brand", "budget", "price", "colour",
    "color", "waist", "number", "chahiye", "milega", "dikhao", "bhaiya", "mujhe",
    "mere", "liye", "aapke", "paas", "wala", "matlab", "nahi", "saadhe", "hazaar",
    "rupees", "rupaye", "dont", "don't", "except", "without", "over", "least",
    "shorts", "trousers", "pants", "coat", "boots", "heels", "socks", "scarf",
    "belt", "gloves", "suit", "blazer", "sweater", "cardigan", "leggings",
    "chinos", "cargo",
}

# Size compatibility schemas (grounded in catalogue.csv's 16 categories)
NUMERIC_SHOE_SIZES = {"6", "7", "8", "9", "10", "11"}
NUMERIC_WAIST_SIZES = {"28", "30", "32", "34", "36"}
CLOTHING_SIZES = {"XS", "S", "M", "L", "XL", "XXL"}
SHOE_CATEGORIES = {"running shoes", "sneakers", "sandals"}
WAIST_CATEGORIES = {"jeans"}
UNSIZED_CATEGORIES = {"backpacks", "caps", "headphones", "wallets", "watches"}

_TOKEN_RE = re.compile(
    r"₹[\d,]+(?:\.\d+)?k?|\d+(?:\.\d+)?k?|[A-Za-z0-9]+(?:'[A-Za-z]+)?(?:-[A-Za-z0-9]+)*"
)
_COMMA_NUM_RE = re.compile(r"(?<=\d),(?=\d{3}\b)")
_K_NUM_RE = re.compile(r"\d+(?:\.\d+)?k")
_DIGITS_RE = re.compile(r"\d+(?:\.\d+)?")


def _tokenize_with_raw(text):
    """Tokenize preserving apostrophes/₹/decimals/k-suffixes and returning (lower_tok, raw_tok)."""
    raw_toks = _TOKEN_RE.findall(text)
    out = []
    for rt in raw_toks:
        lt = rt.lower()
        if lt in ("t-shirt", "t-shirts"):
            out.append((lt, rt))
        elif "-" in lt and not lt.startswith("₹"):
            for part_l, part_r in zip(lt.split("-"), rt.split("-")):
                out.append((part_l, part_r))
        else:
            out.append((lt, rt))
    return out


def _parse_number_phrase(toks, idx):
    """Parse an English/Hindi number phrase starting at toks[idx]."""
    n = len(toks)
    t = toks[idx]

    if t.startswith("₹"):
        num_s = t[1:].replace(",", "")
        if num_s.endswith("k"):
            return int(round(float(num_s[:-1]) * 1000)), idx + 1, True
        return int(round(float(num_s))), idx + 1, True

    if _K_NUM_RE.fullmatch(t):
        return int(round(float(t[:-1]) * 1000)), idx + 1, True

    if _DIGITS_RE.fullmatch(t):
        is_decimal = "." in t
        val_num = float(t) if is_decimal else int(t)
        j = idx + 1
        if j < n and toks[j] in THOUSAND_WORDS:
            scaled = int(round(val_num * 1000))
            j += 1
            if not is_decimal and j < n and (toks[j] in NUMBER_WORDS or _DIGITS_RE.fullmatch(toks[j])):
                sub_val, j2, _ = _parse_number_phrase(toks, j)
                if sub_val is not None and 100 <= sub_val < 1000:
                    scaled += sub_val
                    j = j2
            return scaled, j, True
        if j < n and toks[j] in HUNDRED_WORDS:
            return int(round(val_num * 100)), j + 1, True
        if is_decimal:
            return None, idx, False
        return val_num, j, val_num >= 100

    if t in FRAC_PREFIX_OFFSETS and idx + 1 < n and toks[idx + 1] in NUMBER_WORDS:
        base = NUMBER_WORDS[toks[idx + 1]] + FRAC_PREFIX_OFFSETS[t]
        j = idx + 2
        if j < n and toks[j] in THOUSAND_WORDS:
            return int(round(base * 1000)), j + 1, True
        if j < n and toks[j] in HUNDRED_WORDS:
            return int(round(base * 100)), j + 1, True

    if t in DIRECT_FRAC_WORDS:
        base = DIRECT_FRAC_WORDS[t]
        j = idx + 1
        if j < n and toks[j] in THOUSAND_WORDS:
            return int(round(base * 1000)), j + 1, True
        if j < n and toks[j] in HUNDRED_WORDS:
            return int(round(base * 100)), j + 1, True

    if t not in NUMBER_WORDS:
        return None, idx, False

    total = 0
    current = 0
    j = idx
    has_scale = False
    while j < n:
        w = toks[j]
        if w in NUMBER_WORDS:
            current += NUMBER_WORDS[w]
            j += 1
        elif w in HUNDRED_WORDS:
            current = (current or 1) * 100
            total += current
            current = 0
            has_scale = True
            j += 1
            break
        elif w in THOUSAND_WORDS:
            total += (current or 1) * 1000
            current = 0
            has_scale = True
            j += 1
        else:
            break
    total += current
    return total, j, (has_scale or total >= 100)


def _is_negated(toks, i):
    """Detect explicit local negation immediately preceding token index i."""
    k = i - 1 if i >= 1 and toks[i - 1] in {"a", "an", "the", "any"} else i
    if k >= 1 and toks[k - 1] in {"not", "except", "without", "excluding"}:
        return True
    if k >= 2 and tuple(toks[k - 2:k]) in {
        ("don't", "want"), ("dont", "want"),
        ("don't", "need"), ("dont", "need"),
        ("do", "not"), ("no", "more"),
    }:
        return True
    if k >= 3 and tuple(toks[k - 3:k]) in {("do", "not", "want"), ("do", "not", "need")}:
        return True
    return False


def _is_min_price_context(toks, i, j):
    """Return True if number at toks[i:j] expresses a lower bound (min_price) or range start."""
    n = len(toks)
    if i >= 2 and toks[i - 2] in {"not", "no", "nothing"} and toks[i - 1] in {"above", "over", "exceeding", "beyond"}:
        return False
    if (
        i >= 3
        and toks[i - 3] in {"not", "no", "nothing"}
        and toks[i - 2] in {"above", "over", "exceeding", "beyond"}
        and toks[i - 1] in {"rs", "rs.", "rupees", "inr"}
    ):
        return False
    prev2 = set(toks[max(0, i - 2):i])
    if prev2 & {"above", "over", "min", "minimum", "exceeding", "beyond"}:
        return True
    if i >= 2 and tuple(toks[i - 2:i]) in {("at", "least"), ("greater", "than"), ("starting", "from"), ("starting", "at")}:
        return True
    if i >= 2 and tuple(toks[i - 2:i]) == ("more", "than"):
        if i < 3 or toks[i - 3] not in {"not", "no", "nothing"}:
            return True
    # Range start: "between X and Y" or "from X to Y"
    if "between" in set(toks[max(0, i - 3):i]) and j < n and toks[j] in {"and", "to"}:
        return True
    if i >= 1 and toks[i - 1] == "from" and j < n and toks[j] == "to":
        return True
    return False


class Agent:
    def __init__(self, tools, commit_threshold=0.85, stability_words=1, max_early_searches=4):
        self.tools = tools
        self.commit_threshold = commit_threshold
        self.stability_words = stability_words
        self.max_early_searches = max_early_searches

        cat = load_catalogue()
        brand_phrases = {}
        for row in cat:
            b = row["brand"].strip()
            if b:
                brand_phrases[b.lower()] = b

        # O(1) first-token phrase index, sorted longest-first within each bucket
        self.phrase_index = {}
        self.single_fuzzy_index = {}  # first_char -> list[(word, field, canon)]
        all_phrases = []
        for k, v in CATEGORY_SYNONYMS.items():
            all_phrases.append((tuple(k.split()), "category", v))
        for k, v in COLOUR_SYNONYMS.items():
            all_phrases.append((tuple(k.split()), "colour", v))
        for k, v in SIZE_MULTI_WORD.items():
            all_phrases.append((tuple(k.split()), "size", v))
        for k, v in brand_phrases.items():
            all_phrases.append((tuple(k.split()), "brand", v))
        all_phrases.sort(key=lambda x: len(x[0]), reverse=True)
        for p_toks, field, canon in all_phrases:
            self.phrase_index.setdefault(p_toks[0], []).append((p_toks, len(p_toks), field, canon))
            if len(p_toks) == 1 and len(p_toks[0]) >= 4 and p_toks[0].isalpha():
                w = p_toks[0]
                self.single_fuzzy_index.setdefault(w[0], []).append((w, field, canon))

        self.start("")

    def start(self, request_id):
        self.request_id = request_id
        self.words = []
        self.committed = None
        self.search_cache = {}
        self.early_searches = 0
        self.last_correction_tok = -10

    def _cached_search(self, filters, is_early=False):
        key = tuple(sorted((k, str(v)) for k, v in filters.items() if v is not None))
        if key not in self.search_cache:
            if is_early and self.max_early_searches is not None and self.early_searches >= self.max_early_searches:
                return None
            if is_early:
                self.early_searches += 1
            self.search_cache[key] = self.tools.search("", filters, k=5)
        return self.search_cache[key]

    def _fuzzy_lookup(self, token):
        if len(token) < 4 or not token.isalpha() or token in NON_ATTRIBUTE_WORDS:
            return None
        candidates = self.single_fuzzy_index.get(token[0])
        if not candidates:
            return None
        best_score = 0.0
        best_matches = set()
        for word, field, canon in candidates:
            if abs(len(word) - len(token)) > 2:
                continue
            score = SequenceMatcher(None, token, word).ratio()
            if score >= 0.82:
                if score > best_score:
                    best_score = score
                    best_matches = {(field, canon)}
                elif score == best_score:
                    best_matches.add((field, canon))
        if len(best_matches) == 1:
            return next(iter(best_matches))
        return None

    def _extract_filters(self, words):
        text = " ".join(words)
        text_norm = _COMMA_NUM_RE.sub("", text)
        pairs = _tokenize_with_raw(text_norm)
        toks = [p[0] for p in pairs]
        raw_toks = [p[1] for p in pairs]

        filters = {}
        last_filter_end = 0
        n = len(toks)
        i = 0
        while i < n:
            t = toks[i]

            # Explicit reset: "any brand", "any colour", "any size", "any budget"
            if t == "any" and i + 1 < n and toks[i + 1] in ANY_FIELD_RESET:
                for k in ANY_FIELD_RESET[toks[i + 1]]:
                    filters.pop(k, None)
                i += 2
                last_filter_end = i
                continue

            # 1. Exact phrase match (category, colour, multi-word size, brand)
            matched = False
            bucket = self.phrase_index.get(t)
            if bucket:
                for p_toks, plen, field, canon in bucket:
                    if i + plen <= n and tuple(toks[i:i + plen]) == p_toks:
                        if _is_negated(toks, i):
                            if filters.get(field) == canon:
                                filters.pop(field, None)
                        else:
                            filters[field] = canon
                        i += plen
                        last_filter_end = i
                        matched = True
                        break
            if matched:
                continue

            # 2. Single-word alphabetic sizes
            rt = raw_toks[i]
            if t in SIZE_SINGLE_WORD:
                prev_t = toks[i - 1] if i > 0 else ""
                next_t = toks[i + 1] if i + 1 < n else ""
                has_size_context = prev_t in SIZE_CUES or next_t in SIZE_CUES or prev_t == "in"
                if t not in {"s", "m", "l"} or has_size_context or rt in {"S", "M", "L"}:
                    canon_size = SIZE_SINGLE_WORD[t]
                    if _is_negated(toks, i):
                        if filters.get("size") == canon_size:
                            filters.pop("size", None)
                    else:
                        filters["size"] = canon_size
                    i += 1
                    last_filter_end = i
                    continue

            # 3. Numbers -> price bounds vs numeric size
            val, j, is_price = _parse_number_phrase(toks, i)
            if val is not None:
                prev_one = toks[i - 1] if i > 0 else ""
                next_one = toks[j] if j < n else ""
                is_explicit_size = (prev_one in SIZE_CUES or next_one in SIZE_CUES) and val < 100

                if is_explicit_size and str(val) in (NUMERIC_SHOE_SIZES | NUMERIC_WAIST_SIZES):
                    filters["size"] = str(val)
                    last_filter_end = j
                else:
                    prev_toks = set(toks[max(0, i - 2):i])
                    next_toks = set(toks[j:min(n, j + 2)])
                    if (is_price or (prev_toks & PRICE_PREFIX_CUES) or (next_toks & PRICE_POSTFIX_CUES)) and val >= 100:
                        if _is_min_price_context(toks, i, j):
                            filters["min_price"] = val
                        else:
                            filters["max_price"] = val
                        last_filter_end = j
                    elif str(val) in (NUMERIC_SHOE_SIZES | NUMERIC_WAIST_SIZES) and not is_price:
                        filters["size"] = str(val)
                        last_filter_end = j
                i = j
                continue

            # 4. Conservative typo fallback for unseen misspellings (e.g. "blak sneekers")
            fuzzy = self._fuzzy_lookup(t)
            if fuzzy:
                field, canon = fuzzy
                if _is_negated(toks, i):
                    if filters.get(field) == canon:
                        filters.pop(field, None)
                else:
                    filters[field] = canon
                i += 1
                last_filter_end = i
                continue

            i += 1

        cat = filters.get("category")
        if cat in UNSIZED_CATEGORIES:
            filters.pop("size", None)
        elif cat in SHOE_CATEGORIES and filters.get("size") not in NUMERIC_SHOE_SIZES:
            if filters.get("size") in CLOTHING_SIZES or filters.get("size") in NUMERIC_WAIST_SIZES:
                filters.pop("size", None)
        elif cat in WAIST_CATEGORIES and filters.get("size") not in NUMERIC_WAIST_SIZES:
            if filters.get("size") in CLOTHING_SIZES or filters.get("size") in NUMERIC_SHOE_SIZES:
                filters.pop("size", None)

        return filters, toks, last_filter_end

    def _compute_confidence(self, filters, toks, hits, last_filter_end):
        if not hits or len(hits) != 1:
            return 0.0

        ntoks = len(toks)
        last = toks[-1] if toks else ""
        if last in PENDING_MODIFIERS:
            return 0.1
        if ntoks - self.last_correction_tok <= 2:
            return 0.15

        toks_stable = ntoks - last_filter_end
        if toks_stable < self.stability_words:
            return 0.45

        n_filters = sum(
            1 for k in ("category", "colour", "size", "brand", "max_price", "min_price")
            if filters.get(k) is not None
        )
        tail_words = toks[max(0, ntoks - toks_stable):]
        in_closing = any(w in CLOSING_CUES for w in tail_words)

        conf = 0.72
        if n_filters >= 4:
            conf += 0.10
        elif n_filters == 3:
            conf += 0.05
        if in_closing:
            conf += 0.14
        if toks_stable >= 3:
            conf += 0.06
        if self.last_correction_tok >= 0:
            conf += 0.04
        return min(conf, 0.99)

    def _should_search_early(self, filters, toks, last_filter_end):
        ntoks = len(toks)
        if ntoks - last_filter_end < self.stability_words:
            return False
        if toks and toks[-1] in PENDING_MODIFIERS:
            return False
        n_filters = sum(
            1 for k in ("category", "colour", "size", "brand", "max_price", "min_price")
            if filters.get(k) is not None
        )
        if n_filters >= 3:
            return True
        if filters.get("brand") and n_filters >= 2:
            return True
        return False

    def observe(self, word):
        self.words.append(word)
        filters, toks, last_filter_end = self._extract_filters(self.words)

        if toks and toks[-1] in CORRECTION_WORDS:
            self.last_correction_tok = len(toks)

        out = {"filters": dict(filters)}
        if self.committed is not None:
            return out

        if not self._should_search_early(filters, toks, last_filter_end):
            out["confidence"] = 0.0
            return out

        hits = self._cached_search(filters, is_early=True)
        if hits is None:
            out["confidence"] = 0.0
            return out

        conf = self._compute_confidence(filters, toks, hits, last_filter_end)
        out["confidence"] = round(conf, 3)

        if len(hits) == 1 and conf >= self.commit_threshold:
            self.committed = hits[0]["product_id"]
            out["commit"] = self.committed

        return out

    def finish(self):
        filters, _, _ = self._extract_filters(self.words)
        text = " ".join(self.words).lower()

        hits = self._cached_search(filters, is_early=False)
        if hits:
            return hits[0]["product_id"]

        for drop in ("min_price", "max_price", "size", "brand", "colour", "category"):
            if drop in filters:
                relaxed = dict(filters)
                relaxed.pop(drop, None)
                hits = self.tools.search(text, relaxed, k=1)
                if hits:
                    return hits[0]["product_id"]

        hits = self.tools.search(text, {}, k=1)
        return hits[0]["product_id"] if hits else None
