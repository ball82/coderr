# Coderr Backend

REST API for **Coderr**, a freelancer platform where business users offer services
in three packages (basic, standard, premium) and customers order and review them.

Built with **Django** and **Django REST Framework**. The frontend is not part of this
repository.

## Tech stack

- Python 3.12+ (developed with Python 3.14)
- Django 6.1, Django REST Framework 3.18
- Token authentication (`rest_framework.authtoken`)
- django-filter, django-cors-headers, python-dotenv
- SQLite (development database)

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/ball82/coderr.git
cd coderr
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv env
source env/bin/activate        # macOS / Linux
env\Scripts\activate           # Windows
```

### 3. Install the dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the `.env` file

The secret key is not stored in the repository. Copy the example file:

```bash
cp .env.example .env
```

Then generate a key and paste it into `.env` as the value of `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Create the database

```bash
python manage.py migrate
```

### 6. (Optional) Create an admin user

```bash
python manage.py createsuperuser
```

The admin panel is available at http://127.0.0.1:8000/admin/.

### 7. Start the server

```bash
python manage.py runserver
```

The API is now available at **http://127.0.0.1:8000/api/**.

## Guest users for the frontend

The frontend has two guest login buttons. They only work if these two users exist
in the database:

| Type     | Username | Password   |
|----------|----------|------------|
| Customer | `andrey` | `asdasd`   |
| Business | `kevin`  | `asdasd24` |

With the server running, create them in a second terminal:

```bash
curl -X POST http://127.0.0.1:8000/api/registration/ \
  -H "Content-Type: application/json" \
  -d '{"username": "andrey", "email": "andrey@example.com", "password": "asdasd", "repeated_password": "asdasd", "type": "customer"}'

curl -X POST http://127.0.0.1:8000/api/registration/ \
  -H "Content-Type: application/json" \
  -d '{"username": "kevin", "email": "kevin@example.com", "password": "asdasd24", "repeated_password": "asdasd24", "type": "business"}'
```

You can also register them with the registration form of the frontend.

## Using the frontend

The frontend calls the API at `http://127.0.0.1:8000/api/`. CORS is allowed for
`http://127.0.0.1:5500` and `http://localhost:5500` (e.g. VS Code Live Server).
If you serve the frontend from another address, add it to `CORS_ALLOWED_ORIGINS`
in `core/settings.py`.

## Authentication

Registration and login return a token. Send it with every protected request:

```
Authorization: Token <your-token>
```

## Endpoints

| Method        | URL                                             | Access                                  |
|---------------|-------------------------------------------------|-----------------------------------------|
| POST          | `/api/registration/`                            | everyone                                |
| POST          | `/api/login/`                                   | everyone                                |
| GET, PATCH    | `/api/profile/{user_id}/`                       | logged in; PATCH only the owner         |
| GET           | `/api/profiles/business/`                       | logged in                               |
| GET           | `/api/profiles/customer/`                       | logged in                               |
| GET, POST     | `/api/offers/`                                  | GET everyone; POST only business users  |
| GET           | `/api/offers/{id}/`                             | logged in                               |
| PATCH, DELETE | `/api/offers/{id}/`                             | only the creator                        |
| GET           | `/api/offerdetails/{id}/`                       | logged in                               |
| GET, POST     | `/api/orders/`                                  | logged in; POST only customers          |
| PATCH         | `/api/orders/{id}/`                             | only the business user of the order     |
| GET           | `/api/order-count/{business_user_id}/`          | logged in                               |
| GET           | `/api/completed-order-count/{business_user_id}/`| logged in                               |
| GET, POST     | `/api/reviews/`                                 | logged in; POST only customers          |
| PATCH, DELETE | `/api/reviews/{id}/`                            | only the author                         |
| GET           | `/api/base-info/`                               | everyone                                |

### Query parameters

- **`/api/offers/`**: `creator_id`, `min_price`, `max_delivery_time`, `search`
  (title and description), `ordering` (`updated_at`, `min_price`), `page`,
  `page_size` (default 6)
- **`/api/reviews/`**: `business_user_id`, `reviewer_id`, `ordering`
  (`updated_at`, `rating`)

## Notes

- **Profile URL:** `{user_id}` in `/api/profile/{user_id}/` is the id of the user,
  not of the profile. The profile type cannot be changed.
- **Offers** are created with exactly three details (`basic`, `standard`,
  `premium`). On PATCH, details are matched by their `offer_type` and keep their ids.
  `revisions: -1` means unlimited revisions.
- **Images** (profile picture, offer image) are uploaded with `multipart/form-data`.
  In development (`DEBUG = True`) they are served from `/media/`.
- **Orders** store a copy of the offer detail. If the business user changes the offer
  later, existing orders stay the same.
- **Reviews:** a customer can review each business user only once.
- `average_rating` in `/api/base-info/` is rounded to one decimal place and is `0`
  if there are no reviews yet.

## Running the tests

```bash
python manage.py test
```

With a coverage report:

```bash
coverage run manage.py test
coverage report
```

Code style is checked with flake8:

```bash
flake8
```

## Project structure

```
core/            settings and main URL configuration
auth_app/        registration and login
profile_app/     profiles of customers and business users
offers_app/      offers and their three packages
orders_app/      orders and order counts
reviews_app/     reviews
base_info_app/   platform statistics
```

Every app keeps its API code (serializers, views, urls, permissions) in an `api/`
folder.
