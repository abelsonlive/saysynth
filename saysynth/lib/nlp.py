"""
Utilities for extracting phonemes and syllables from english text.
"""

from functools import lru_cache
from typing import List, Tuple

import nltk
from nltk.corpus import cmudict
from nltk.tokenize import word_tokenize

from ..constants import G2P_PHONEMES_TO_SAY_PHONEMES, SAY_PHONEME_BREATH


# ensure NLTK resources are downloaded
def _ensure_nltk_data():
    """Ensure NLTK data is downloaded only when needed."""

    try:
        # Check if cmudict is available
        nltk.data.find("corpora/cmudict")
    except LookupError:
        nltk.download("cmudict", quiet=True)

    try:
        # Check if new punkt_tab tokenizer is available
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        try:
            nltk.download("punkt_tab", quiet=True)
        except Exception:
            # Fallback to older punkt if punkt_tab fails
            nltk.download("punkt", quiet=True)

    try:
        # Check if new English POS tagger is available
        nltk.data.find("taggers/averaged_perceptron_tagger_eng")
    except LookupError:
        try:
            nltk.download("averaged_perceptron_tagger_eng", quiet=True)
        except Exception:
            # Fallback to older tagger if new one fails
            nltk.download("averaged_perceptron_tagger", quiet=True)


# Download NLTK data on module import
_ensure_nltk_data()


G2P = None
CMU = None
VOWELS = "aeiouy"


@lru_cache(maxsize=1024)
def word_to_g2p_phonemes(text: str) -> List[str]:
    """
    Extract g2p phonemes from a text.

    Args:
        text: A text to extract phonemes from
    """
    global G2P
    if not G2P:
        from g2p_en import G2p

        G2P = G2p()
    return G2P(text)


def word_to_say_phonemes(word: str) -> List[str]:
    """
    Extract Apple SpeechSynthesis phonemes from a word.

    Args:
        word: A word to extract phonemes from
    """
    if word == SAY_PHONEME_BREATH:
        return [SAY_PHONEME_BREATH]
    return [G2P_PHONEMES_TO_SAY_PHONEMES.get(p, "") for p in word_to_g2p_phonemes(word)]


@lru_cache(maxsize=1024)
def word_to_syllable_count(word: str) -> int:
    """
    Compute the syllable count of a word, using CMU if the word is present in the
    corpus, otherwise [follow this implementation](https://stackoverflow.com/questions/14541303/count-the-number-of-syllables-in-a-word).

    Args:
        word: A word to compute syllables for.
    """
    global CMU
    if not CMU:
        CMU = cmudict.dict()
    try:
        return [len(list(y for y in x if y[-1].isdigit())) for x in CMU[word.lower()]][
            0
        ]
    except KeyError:
        # if word not found in cmudict
        # referred from stackoverflow.com/questions/14541303/count-the-number-of-syllables-in-a-word
        count = 0
        word = word.lower()
        if word[0] in VOWELS:
            count += 1
        for index in range(1, len(word)):
            if word[index] in VOWELS and word[index - 1] not in VOWELS:
                count += 1
        if word.endswith("e"):
            count -= 1
        if word.endswith("le"):
            count += 1
        if count == 0:
            count += 1
        return count


@lru_cache(maxsize=1024)
def process_text_for_say(text: str) -> List[Tuple[str, int, List[str]]]:
    """
    Get a list of phonemes + syllable counts for each word in a text.
    Args:
        text: A text to process.
    """
    # The @ symbol connotes a breath in say.
    return [
        (word, word_to_syllable_count(word), word_to_say_phonemes(word))
        if word not in [",", ".", "?", "!", "-", ":", ";"]
        else ("", 1, ["%"])  # silence
        for word in word_tokenize(text)
    ]
