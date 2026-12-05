from dataclasses import dataclass
import re
from typing import Optional
from urllib.parse import urlsplit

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


def _find_course_card(link: Tag) -> Tag:
    course_path = urlsplit(str(link.get("href", ""))).path.rstrip("/")
    card = link

    for ancestor in link.parents:
        if not isinstance(ancestor, Tag):
            continue
        if ancestor.name not in ("article", "div", "li", "section"):
            continue

        course_paths = {
            urlsplit(str(course_link.get("href", ""))).path.rstrip("/")
            for course_link in ancestor.select("a[href*='/courses/']")
        }
        if course_paths != {course_path}:
            break
        card = ancestor

    return card


def get_all_courses(url: str = BASE_URL) -> list[Course]:
    soup = fetch_soup(url)
    course_links = soup.select("a[href*='/courses/']")

    courses_by_name: dict[str, Course] = {}

    for link in course_links:
        course = parse_course_card(_find_course_card(link))
        if not course or not course.name:
            continue

        name_key = course.name.casefold()
        existing = courses_by_name.get(name_key)
        if existing:
            course = Course(
                name=existing.name,
                short_description=(
                    existing.short_description or course.short_description
                ),
                duration=existing.duration or course.duration,
                modules=(
                    existing.modules
                    if existing.modules is not None
                    else course.modules
                ),
                topics=(
                    existing.topics
                    if existing.topics is not None
                    else course.topics
                ),
            )
        courses_by_name[name_key] = course

    return list(courses_by_name.values())
