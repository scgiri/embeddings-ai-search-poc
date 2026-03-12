"""
database.py
-----------
Creates a local SQLite database, seeds it with sample volunteer profiles
and volunteer opportunities, and exposes helpers to read them back out.
"""

import sqlite3
from typing import Any

from config import SQLITE_DB_PATH

# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SAMPLE_VOLUNTEERS: list[dict[str, Any]] = [
    {
        "id": "v001",
        "name": "Alice Johnson",
        "skills": "Python, data analysis, machine learning, teaching",
        "interests": "STEM education, youth mentorship, coding bootcamps",
        "availability": "weekends",
        "location": "Seattle, WA",
    },
    {
        "id": "v002",
        "name": "Marcus Rivera",
        "skills": "fundraising, event planning, public speaking, nonprofit management",
        "interests": "community outreach, food security, homelessness",
        "availability": "weekday evenings",
        "location": "Seattle, WA",
    },
    {
        "id": "v003",
        "name": "Priya Nair",
        "skills": "nursing, first aid, CPR, health education",
        "interests": "healthcare access, elderly care, mental health",
        "availability": "flexible",
        "location": "Bellevue, WA",
    },
    {
        "id": "v004",
        "name": "Jordan Kim",
        "skills": "carpentry, plumbing, electrical work, project management",
        "interests": "affordable housing, disaster relief, community building",
        "availability": "weekends",
        "location": "Tacoma, WA",
    },
    {
        "id": "v005",
        "name": "Sofia Patel",
        "skills": "graphic design, social media, content creation, photography",
        "interests": "arts education, environmental advocacy, animal welfare",
        "availability": "remote, flexible",
        "location": "Remote",
    },
    {
        "id": "v006",
        "name": "David Okafor",
        "skills": "legal research, immigration law, community advocacy",
        "interests": "refugee support, civil rights, immigrant services",
        "availability": "weekday evenings",
        "location": "Seattle, WA",
    },
    {
        "id": "v007",
        "name": "Emma Chen",
        "skills": "curriculum development, ESL teaching, tutoring, Mandarin",
        "interests": "literacy, immigrant integration, adult education",
        "availability": "weekday mornings",
        "location": "Bellevue, WA",
    },
    {
        "id": "v008",
        "name": "Liam Foster",
        "skills": "web development, UX design, accessibility, JavaScript",
        "interests": "digital literacy, nonprofit technology, open source",
        "availability": "remote, weekends",
        "location": "Remote",
    },
]

SAMPLE_OPPORTUNITIES: list[dict[str, Any]] = [
    {
        "id": "o001",
        "title": "STEM Mentor for High School Students",
        "description": (
            "Mentor high school students in coding and data science. "
            "Guide project work, help with Python exercises, and inspire "
            "the next generation of technologists."
        ),
        "required_skills": "programming, mentorship, communication, Python",
        "location": "Seattle, WA",
    },
    {
        "id": "o002",
        "title": "Food Bank Weekend Volunteer",
        "description": (
            "Sort and distribute food donations every Saturday morning. "
            "Ideal for someone passionate about food security and direct "
            "community service."
        ),
        "required_skills": "physical stamina, teamwork, reliability",
        "location": "Seattle, WA",
    },
    {
        "id": "o003",
        "title": "Mobile Health Clinic Assistant",
        "description": (
            "Support nurses and physicians at pop-up health clinics serving "
            "underserved communities. Tasks include patient intake, health "
            "screenings, and health education."
        ),
        "required_skills": "nursing, first aid, empathy, health education",
        "location": "Bellevue, WA",
    },
    {
        "id": "o004",
        "title": "Habitat for Humanity Build Day",
        "description": (
            "Help construct affordable homes on weekends. Volunteers with "
            "construction skills are especially welcome, but no experience "
            "is required."
        ),
        "required_skills": "construction, physical labor, teamwork",
        "location": "Tacoma, WA",
    },
    {
        "id": "o005",
        "title": "Nonprofit Brand Refresh (Remote)",
        "description": (
            "Redesign social media assets, update the website look and feel, "
            "and create a new brand guide for a small environmental nonprofit. "
            "Fully remote."
        ),
        "required_skills": "graphic design, social media, branding, Canva or Adobe",
        "location": "Remote",
    },
    {
        "id": "o006",
        "title": "Immigration Legal Clinic Volunteer",
        "description": (
            "Assist immigration attorneys during weekly legal aid clinics. "
            "Help with intake interviews, document preparation, and case research "
            "for asylum seekers."
        ),
        "required_skills": "legal research, immigration law, language skills",
        "location": "Seattle, WA",
    },
    {
        "id": "o007",
        "title": "ESL Tutor for Adult Learners",
        "description": (
            "Teach conversational English to adult immigrants on weekday mornings. "
            "Curriculum and materials provided. Bilingual skills a plus."
        ),
        "required_skills": "ESL teaching, tutoring, patience, communication",
        "location": "Bellevue, WA",
    },
    {
        "id": "o008",
        "title": "Nonprofit Website Accessibility Audit (Remote)",
        "description": (
            "Review and improve the accessibility of a disability-services nonprofit "
            "website. Fix WCAG violations, improve keyboard navigation, and document "
            "findings."
        ),
        "required_skills": "web development, accessibility, HTML, JavaScript",
        "location": "Remote",
    },
]

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and insert seed data (idempotent)."""
    with _get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS volunteers (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                skills      TEXT NOT NULL,
                interests   TEXT NOT NULL,
                availability TEXT NOT NULL,
                location    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS opportunities (
                id              TEXT PRIMARY KEY,
                title           TEXT NOT NULL,
                description     TEXT NOT NULL,
                required_skills TEXT NOT NULL,
                location        TEXT NOT NULL
            );
            """
        )

        # Insert seed data only if tables are empty
        existing_volunteers = conn.execute("SELECT COUNT(*) FROM volunteers").fetchone()[0]
        if existing_volunteers == 0:
            conn.executemany(
                "INSERT INTO volunteers VALUES (:id, :name, :skills, :interests, :availability, :location)",
                SAMPLE_VOLUNTEERS,
            )

        existing_opportunities = conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]
        if existing_opportunities == 0:
            conn.executemany(
                "INSERT INTO opportunities VALUES (:id, :title, :description, :required_skills, :location)",
                SAMPLE_OPPORTUNITIES,
            )

        conn.commit()
    print(f"[DB] Initialised '{SQLITE_DB_PATH}' with seed data.")


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------


def get_volunteers() -> list[dict[str, Any]]:
    """Return all volunteer rows as plain dicts."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT * FROM volunteers").fetchall()
    return [dict(row) for row in rows]


def get_opportunities() -> list[dict[str, Any]]:
    """Return all opportunity rows as plain dicts."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT * FROM opportunities").fetchall()
    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Text builders — turn a DB row into a single string for embedding
# ---------------------------------------------------------------------------


def volunteer_to_text(v: dict[str, Any]) -> str:
    """Flatten a volunteer profile into a natural-language sentence."""
    return (
        f"{v['name']} is a volunteer based in {v['location']} "
        f"available {v['availability']}. "
        f"Skills: {v['skills']}. "
        f"Interests: {v['interests']}."
    )


def opportunity_to_text(o: dict[str, Any]) -> str:
    """Flatten an opportunity into a natural-language sentence."""
    return (
        f"Opportunity: {o['title']} in {o['location']}. "
        f"{o['description']} "
        f"Required skills: {o['required_skills']}."
    )
