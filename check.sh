cd simon_project 
cp .env.example .env
docker compose up -d
docker compose exec web python manage.py check
