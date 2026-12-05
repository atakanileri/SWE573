"""The FastAPI app.

Startup creates the tables, makes sure the counter row exists, and loads
the sample crafts the first time. The pages in /frontend are served by
this same process, so the browser and the API share one origin.
"""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import database
from app.models import Counter
from app.routers import (
    analytics,
    auth_routes,
    contributions,
    counter,
    crafts,
    health,
    images,
    moderation,
    proposals,
    verify,
)
from app.seed import demo_email, ensure_demo_admin, seed
from app.vocabulary import ensure_official_vocabulary

logger = logging.getLogger("crafts")

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logging.basicConfig(level=logging.INFO)
    database.init_db()
    db = database.SessionLocal()
    try:
        if db.get(Counter, 1) is None:
            db.add(Counter(id=1, value=0))
            db.commit()
        if os.environ.get("SEED_DEMO_DATA", "1").strip() != "0" and seed(db):
            # The password is not logged. It is the README default, or
            # whatever DEMO_PASSWORD was set to on this machine.
            logger.info(
                "Test login created for %s. Later startups leave that account as it is.",
                demo_email(),
            )
        # These two run even when seed() skipped. Render already has users,
        # and create_all will not add a column to that table. The new tables
        # are filled here. See docs/adr/008-tag-approval.md.
        ensure_official_vocabulary(db)
        ensure_demo_admin(db)
        logger.info("Indigenous Crafts prototype is up. API docs: /docs")
    finally:
        db.close()
    yield


app = FastAPI(
    title="Indigenous Crafts & Arts API",
    version="0.1.0",
    description=(
        "Prototype API for the SWE 573 Indigenous Crafts & Arts site. "
        "Register creates an unverified account and emails a one-time link "
        "that expires in 24 hours (GET /verify-email). Login is refused until "
        "that link is opened. POST /api/auth/resend-verification sends it "
        "again, at most once a minute. An account with no row in "
        "email_verifications, including seeded users, can still log in. "
        "If SMTP_HOST is unset, the link is written to the log instead of "
        "being sent. "
        "Craft routes need a login token (Authorize button, top right). "
        "A draft is a craft with status \"draft\". It only needs a title, "
        "only its author can read it, and it is left out of the feed and of "
        "search. Publish it later with PUT, once the required fields are set, "
        "including at least one photo uploaded to /api/crafts/{id}/images. "
        "Photos are stored in the database. image_url is only a fallback "
        "for an older post that has no upload. "
        "A published size is height and width, or a diameter, with a unit "
        "(cm, mm, m, or inch). Depth may be empty. An optional YouTube link "
        "has to be a youtube.com or youtu.be video. "
        "A craft can list optional parts (name, material, color, and a short "
        "detail). A craft with no parts still publishes. "
        "Picking a category can also store a few optional answers "
        "(GET /api/category-fields). They are not required to publish. "
        "A published post can be reported. An admin lists those reports and "
        "can dismiss one, or hide the post and later restore or delete it. "
        "On a published post, any logged-in user can add a story (their own "
        "experience with the same or a similar craft) or a comment. Those "
        "are two flat lists, newest first. They are not the author's "
        "backstory, and they have no replies. The person who wrote an entry "
        "can delete it. An admin can delete any. "
        "An admin can also read traffic numbers: visits, new users, and new "
        "published posts (total, last 7 days, last 30 days, and one count "
        "per UTC day for the graph). "
        "POST /api/visits records one page view and does not need a login. "
        "GET /api/admin/analytics is admin only. "
        "A post can also store a map pin or an area of 1 to 50 km. The place "
        "name is still required to publish. Other people see the pin, or only "
        "the circle when the author chose an area. "
        "Health and the counter are open on purpose, so you can try them "
        "here without logging in. The counter is only there to show that a "
        "request reaches the database and comes back. It is not the visit count."
    ),
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(counter.router)
app.include_router(auth_routes.router)
app.include_router(verify.router)
app.include_router(crafts.router)
app.include_router(images.router)
app.include_router(contributions.router)
app.include_router(proposals.router)
app.include_router(moderation.router)
app.include_router(analytics.router)

if FRONTEND_DIR.is_dir():
    # Mounted last so /docs, /openapi.json and /api stay with FastAPI.
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
