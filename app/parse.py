from dataclasses import dataclass
import re
from typing import Optional

from bs4 import BeautifulSoup
from bs4.element import Tag
import requests

BASE_URL = "https://mate.academy/en"
REQUEST_TIMEOUT = 15


@dataclass
class Course:
    name: str
    short_description: str
    duration: str
    modules: Optional[int] = None
    topics: Optional[int] = None


def fetch_soup(url: str = BASE_URL) -> BeautifulSoup:
    response = requests.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def _extract_count(text: str, pattern: str) -> Optional[int]:
    match = re.search(pattern, text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def parse_course_card(card: Tag) -> Optional[Course]:
    title_el = card.find(["h2", "h3", "h4"])
    if not title_el:
        title_el = card.find("a", href=re.compile(r"/courses/"))
        if not title_el:
            return None

    name = title_el.get_text(" ", strip=True)
    card_text = card.get_text(" | ", strip=True)

    paragraphs = [
        p.get_text(" ", strip=True)
        for p in card.find_all("p")
        if p.get_text(" ", strip=True)
    ]
    short_description = paragraphs[0] if paragraphs else ""

    duration_match = re.search(
        r"(\d+\+?\s*(?:months?|weeks?|hours?))",
        card_text,
        re.IGNORECASE,
    )
    duration = duration_match.group(1) if duration_match else ""

    modules = _extract_count(card_text, r"(\d+)\s*modules?")
    topics = _extract_count(card_text, r"(\d+)\s*topics?")

    return Course(
        name=name,
        short_description=short_description,
        duration=duration,
        modules=modules,
        topics=topics,
    )


def get_all_courses(url: str = BASE_URL) -> list[Course]:
    soup = fetch_soup(url)
    course_links = soup.select("a[href*='/courses/']")

    courses: list[Course] = []
    seen_names: set[str] = set()

    for link in course_links:
        container = link.find_parent(["article", "div", "li"]) or link
        course = parse_course_card(container)
        if course and course.name and course.name not in seen_names:
            seen_names.add(course.name)
            courses.append(course)

    return courses
