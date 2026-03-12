# E-commerce Review Moderation System

**Lab Assignment - Class 2 (Checkpoint 1)**
**Team Members:** Emil Allahverdiyev, Ulfan Ibrahimov

An AI-powered middleware system that automatically moderates e-commerce product reviews using OpenAI, connecting WordPress/WooCommerce with intelligent content analysis.

## Architecture

The system integrates three distinct components:

1. **No-code Component:** WordPress + WooCommerce - serves as the storefront and handles the user system with role management (Customers, Moderators, Admins).

2. **AI Component:** OpenAI API (GPT-4o-mini) - analyzes incoming reviews for spam, toxicity, and policy violations, returning structured risk scores.

3. **Custom Programmed Component:** Python + FastAPI - this middleware captures webhooks from WordPress, sends review text to OpenAI, processes the AI response, and executes business logic.

```
┌──────────────────┐     Webhook      ┌──────────────────┐     API Call     ┌──────────────┐
│                  │ ──────────────>   │                  │ ─────────────>   │              │
│   WordPress /    │   (new review)    │   FastAPI         │                  │  OpenAI API  │
│   WooCommerce    │ <──────────────   │   Middleware      │ <─────────────   │  (GPT-4o)    │
│                  │   (update status) │                  │   (AI verdict)   │              │
└──────────────────┘                   └──────────────────┘                  └──────────────┘
                                              │
                                              │
                                       ┌──────────────┐
                                       │   SQLite DB   │
                                       │  (reviews,    │
                                       │   users,      │
                                       │   audit log)  │
                                       └──────────────┘
```

## Moderation Flow

1. A customer submits a review on WooCommerce
2. WordPress sends a webhook to the FastAPI middleware
3. The middleware forwards the review text to OpenAI for analysis
4. OpenAI returns scores: `spam_score`, `toxicity_score`, `policy_violation`, `reasoning`
5. Business logic applies thresholds:
   - **Auto-approve:** spam < 0.3 AND toxicity < 0.3 AND no policy violation
   - **Hold for review:** moderate scores (sent to moderator queue)
   - **Auto-reject:** spam > 0.8 OR toxicity > 0.8
   - **Escalate:** user has 3+ violations → flagged for admin
6. The middleware updates the review status on WordPress via REST API

## Project Structure

```
├── main.py                          # FastAPI application entry point
├── app/
│   ├── config.py                    # Settings from .env
│   ├── database.py                  # SQLAlchemy engine & session
│   ├── models.py                    # ORM models (5 tables)
│   ├── schemas.py                   # Pydantic request/response models
│   ├── routers/
│   │   ├── webhooks.py              # POST /webhooks/new-review
│   │   ├── reviews.py               # Moderator CRUD endpoints
│   │   └── admin.py                 # Admin dashboard endpoints
│   └── services/
│       ├── openai_service.py        # OpenAI API integration
│       ├── wordpress_service.py     # WordPress REST API client
│       └── moderation_service.py    # Core business logic
├── tests/
│   ├── test_moderation.py           # Unit tests for decision logic
│   └── test_endpoints.py            # API integration tests
├── seed_data.py                     # Sample data for demos
├── requirements.txt                 # Python dependencies
└── .env.example                     # Environment variable template
```

## Setup & Installation

1. **Clone and install dependencies:**
   ```bash
   git clone <repo-url>
   cd library_project
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your OpenAI API key
   # Set MOCK_WORDPRESS=true for local development
   ```

3. **Run the server:**
   ```bash
   uvicorn main:app --reload
   ```

4. **Seed sample data (optional):**
   ```bash
   python seed_data.py
   ```

5. **Open API docs:** Visit `http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | - | Health check |
| POST | `/webhooks/new-review` | HMAC | WooCommerce webhook receiver |
| GET | `/reviews/` | Moderator+ | List reviews (filter by status) |
| GET | `/reviews/{id}` | Moderator+ | Review detail with AI analysis |
| POST | `/reviews/{id}/approve` | Moderator+ | Approve a review |
| POST | `/reviews/{id}/reject` | Moderator+ | Reject a review |
| POST | `/reviews/{id}/escalate` | Moderator | Escalate to admin |
| GET | `/admin/flagged-users` | Admin | Flagged user list |
| GET | `/admin/stats` | Admin | Dashboard statistics |
| GET | `/admin/moderation-log` | Admin | Audit trail |

## Testing

```bash
pytest tests/ -v
```

## Technologies

- **Python 3.11+** with **FastAPI** (web framework)
- **SQLAlchemy** + **SQLite** (database ORM)
- **OpenAI API** (AI-powered content moderation)
- **httpx** (async HTTP client for WordPress API)
- **Pydantic** (data validation)
- **pytest** (testing)
