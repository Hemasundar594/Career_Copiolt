from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from jobs.extractors import extract_email, extract_skills, html_to_text
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class JobListing:
    source: str
    title: str
    company: str
    location: str
    description: str
    recruiter_email: str
    skills_required: str
    url: str

    def to_dict(self) -> dict:
        return self.__dict__


class JobSearchService:
    def search(self, query: str, location: str, sources: Iterable[str], limit: int = 10) -> list[dict]:
        return asyncio.run(self._search(query, location, sources, limit))

    async def _search(self, query: str, location: str, sources: Iterable[str], limit: int) -> list[dict]:
        listings: list[dict] = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            for source in sources:
                try:
                    listings.extend(await self._search_source(page, source, query, location))
                except Exception as exc:
                    logger.exception("Search failed for %s: %s", source, exc)
            await browser.close()
        return listings[:limit]

    async def _search_source(self, page, source: str, query: str, location: str) -> list[dict]:
        source = source.lower()
        if source == "linkedin":
            url = f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(query)}&location={quote_plus(location)}"
        elif source == "indeed":
            url = f"https://www.indeed.com/jobs?q={quote_plus(query)}&l={quote_plus(location)}"
        elif source == "dice":
            url = f"https://www.dice.com/jobs?q={quote_plus(query)}&location={quote_plus(location)}"
        else:
            url = source

        await page.goto(url, wait_until="domcontentloaded", timeout=45000)
        await page.wait_for_timeout(2500)
        text = html_to_text(await page.content())
        listing = JobListing(
            source=source,
            title=query.title(),
            company="Unknown",
            location=location,
            description=text[:8000],
            recruiter_email=extract_email(text),
            skills_required=", ".join(extract_skills(text)),
            url=url,
        )
        return [listing.to_dict()]


def demo_jobs(query: str, location: str) -> list[dict]:
    description = (
        f"{query} role in {location}. Requires Python, SQL, cloud platforms, stakeholder communication, "
        "resume-ready project impact, and experience building production data or AI systems."
    )
    return [
        {
            "source": "demo",
            "title": query.title(),
            "company": "ExampleTech",
            "location": location,
            "description": description,
            "recruiter_email": "recruiting@example.com",
            "skills_required": "Python, SQL, AWS, AI, communication",
            "url": "https://example.com/careers",
        }
    ]
