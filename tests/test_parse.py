from bs4 import BeautifulSoup

import app.parse as parse_module
from app.parse import get_all_courses

FOR_SURE_THIS_COURSES = [
    "QA",
    "Java",
    "Python",
    "Recruiter",
    "DevOps",
    "Digital",
    "Data"
]  # frontend is web development sometimes


def test_get_all_courses():
    all_courses = get_all_courses()

    course_names = [course.name for course in all_courses]

    for course in FOR_SURE_THIS_COURSES:
        assert any(
            course.lower() in course_name.lower() for course_name in course_names
        ), f"Course '{course}' have not been parsed"


def test_get_all_courses_parses_full_card(monkeypatch):
    soup = BeautifulSoup(
        """
        <div class="course-list">
          <article>
            <a href="/courses/python">Python Developer</a>
            <p>Learn Python programming</p>
            <span>12 months</span>
          </article>
          <article>
            <div class="title"><a href="/courses/qa">QA Engineer</a></div>
            <p>Learn quality assurance</p>
            <span>6 months</span>
          </article>
        </div>
        """,
        "html.parser",
    )
    monkeypatch.setattr(
        parse_module, "fetch_soup", lambda url=parse_module.BASE_URL: soup
    )

    courses = get_all_courses()

    qa_course = next(
        course for course in courses if course.name == "QA Engineer"
    )
    assert qa_course.short_description == "Learn quality assurance"
    assert qa_course.duration == "6 months"


def test_get_all_courses_keeps_richer_duplicate_card(monkeypatch):
    soup = BeautifulSoup(
        """
        <div class="course-list">
          <article>
            <div class="title"><a href="/courses/qa">QA Engineer</a></div>
          </article>
          <article><a href="/courses/python">Python Developer</a></article>
          <article>
            <div class="title"><a href="/courses/qa">QA Engineer</a></div>
            <p>Learn quality assurance</p>
            <span>6 months</span>
          </article>
        </div>
        """,
        "html.parser",
    )
    monkeypatch.setattr(
        parse_module, "fetch_soup", lambda url=parse_module.BASE_URL: soup
    )

    courses = get_all_courses()

    qa_courses = [course for course in courses if course.name == "QA Engineer"]
    assert len(qa_courses) == 1
    assert qa_courses[0].short_description == "Learn quality assurance"
    assert qa_courses[0].duration == "6 months"
