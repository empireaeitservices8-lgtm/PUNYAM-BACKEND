# Punyam Django REST API

A full-featured Django REST Framework API project with a product catalog system including categories, products, and reviews.

## Features

- RESTful API built with Django REST Framework
- Product catalog with categories
- Review system with ratings
- Authentication and authorization
- CORS support for frontend integration
- Filtering, searching, and pagination
- Admin interface for content management

## Project Structure

```
punyam/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── punyam/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── api/
    ├── __init__.py
    ├── apps.py
    ├── models.py
    ├── serializers.py
    ├── views.py
    ├── urls.py
    └── admin.py
```

## Installation

1. **Clone the repository**
   ```bash
   cd /home/nabeee12/Downloads/punyam
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and set your SECRET_KEY and other settings
   ```

5. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server**
   ```bash
   python manage.py runserver
   ```

The API will be available at `http://localhost:8000/api/`

## API Endpoints

### Categories
- `GET /api/categories/` - List all categories
- `POST /api/categories/` - Create a new category (admin only)
- `GET /api/categories/{id}/` - Retrieve a category
- `PUT /api/categories/{id}/` - Update a category (admin only)
- `DELETE /api/categories/{id}/` - Delete a category (admin only)

### Products
- `GET /api/products/` - List all products
- `POST /api/products/` - Create a new product (authenticated)
- `GET /api/products/{id}/` - Retrieve a product
- `PUT /api/products/{id}/` - Update a product (authenticated)
- `DELETE /api/products/{id}/` - Delete a product (authenticated)
- `GET /api/products/{id}/reviews/` - Get reviews for a product
- `GET /api/products/featured/` - Get featured products

### Reviews
- `GET /api/reviews/` - List all reviews
- `POST /api/reviews/` - Create a new review (authenticated)
- `GET /api/reviews/{id}/` - Retrieve a review
- `PUT /api/reviews/{id}/` - Update a review (authenticated, own reviews only)
- `DELETE /api/reviews/{id}/` - Delete a review (authenticated, own reviews only)

## Filtering and Searching

### Products
- Filter by category: `?category=1`
- Filter by active status: `?is_active=true`
- Search: `?search=keyword`
- Order by: `?ordering=-price`

### Reviews
- Filter by product: `?product=1`
- Filter by rating: `?rating=5`
- Order by: `?ordering=-created_at`

## Admin Panel

Access the admin panel at `http://localhost:8000/admin/` to manage categories, products, and reviews.

## Technologies Used

- Django 5.0.7
- Django REST Framework 3.15.2
- django-cors-headers 4.4.0
- django-filter 24.3
- python-decouple 3.8
- psycopg2-binary 2.9.9 (PostgreSQL support)

## License

This project is open source and available for educational purposes.
