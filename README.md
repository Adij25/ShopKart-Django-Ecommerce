# ShopKart — Django E-commerce

ShopKart is a Django e-commerce starter project with category browsing, product details, registration and authentication, a shopping cart, favourites, and a basic cash-on-delivery order flow.

## Requirements

- Python 3.11 or 3.12 (Python 3.12 recommended)
- pip
- SQLite (included with Python) for local development
- MySQL 8+ only if you choose the optional MySQL configuration

## 1. Extract and open the project

Extract the ZIP and open a terminal in the folder containing `manage.py`.

## 2. Create a virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

## 3. Install dependencies

For the default SQLite setup:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For MySQL instead:

```bash
pip install -r requirements-mysql.txt
```

On Windows, `mysqlclient` may require a compatible wheel or the MySQL/MariaDB development build tools. SQLite is the simplest local setup.

## 4. Configure environment variables

Copy `.env.example` to `.env` and set your values. The settings module automatically reads the `.env` file from the project root using `python-decouple`.

For a quick local run, the defaults work without a `.env` file. Before deployment, set a unique `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and the correct `DJANGO_ALLOWED_HOSTS`.

### SQLite (default)

```env
DB_ENGINE=sqlite
```

Django creates `db.sqlite3` in the project folder when migrations are run.

### MySQL (optional)

Create a database and configure:

```env
DB_ENGINE=mysql
DB_NAME=django_shop
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
```

Use `requirements-mysql.txt` so that `mysqlclient` is installed.

## 5. Apply migrations

```bash
python manage.py migrate
```

The migration `0004_store_hardening_and_orders` converts product prices to decimal currency fields, adds indexes and constraints, and creates the order tables.

## 6. Create an admin user

```bash
python manage.py createsuperuser
```

## 7. Run the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ and visit http://127.0.0.1:8000/admin/ for the administration area.

## 8. Populate the ShopKart catalogue (recommended)

The project includes a repeatable seed command that creates **8 categories and 44 sample products** with local product photographs. After running migrations, execute:

```bash
python manage.py seed_products
```

The command is safe to run more than once: it creates missing categories/products and updates the seeded entries without deleting users, carts, favourites, orders, or other catalogue records. Product and category images are included under `media/uploads/catalog_seed/`.

The homepage shows the seeded featured products, new arrivals, and category shortcuts. The remaining products are available from their category collection pages.

To manage the catalogue manually, sign in to `/admin/`. Add or edit Categories and Products there. A category or product is visible when its `status` field is unchecked. Products marked `trending` appear in the Featured Products section. Product stock is controlled by `quantity`.

## Important notes

- Existing uploaded product/category media has been moved into `media/uploads/`; the original image files are retained. New category and product images are validated as images and limited to 5 MB each.
- Local media is served by Django only while `DEBUG=True`. Configure a persistent media-storage service for production.
- Static files should be collected for deployment with `python manage.py collectstatic`.
- Checkout currently places a **Cash on delivery** order. No online payment gateway, shipping provider, email notification, tax engine, or refund workflow is configured.
- Do not use Django's development server in production. Use a production WSGI/ASGI server behind HTTPS and configure static/media hosting.
- Run the automated tests with `python manage.py test shop`.
- The previous database file is not bundled. Configure your database and run migrations, then re-create or import your catalogue data.
