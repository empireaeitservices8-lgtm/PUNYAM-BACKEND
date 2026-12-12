"""
Seed data script for Punyam consultation booking system
Run this script to populate initial data for languages and consultation topics
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'punyam.settings')
django.setup()

from api.models import Language, ConsultationTopic, Astrologer, CustomUser, TimeSlot
from datetime import datetime, timedelta


def seed_languages():
    languages_data = [
        {'name': 'Hindi', 'code': 'hi'},
        {'name': 'English', 'code': 'en'},
        {'name': 'Malayalam', 'code': 'ml'},
        {'name': 'Tamil', 'code': 'ta'},
        {'name': 'Telugu', 'code': 'te'},
    ]

    for lang_data in languages_data:
        Language.objects.get_or_create(
            code=lang_data['code'],
            defaults={'name': lang_data['name']}
        )
    print("Languages seeded successfully!")


def seed_consultation_topics():
    topics_data = [
        {'name': 'Career', 'description': 'Career guidance and professional growth advice'},
        {'name': 'Marriage / Relationship', 'description': 'Relationship and marriage compatibility analysis'},
        {'name': 'Finance', 'description': 'Financial planning and investment guidance'},
        {'name': 'Health & Well-being', 'description': 'Health astrology and wellness advice'},
        {'name': 'Education', 'description': 'Education and academic guidance'},
        {'name': 'Family', 'description': 'Family matters and domestic harmony'},
        {'name': 'Business', 'description': 'Business astrology and entrepreneurship guidance'},
        {'name': 'General Astrology', 'description': 'General life guidance and predictions'},
        {'name': 'Other', 'description': 'Other consultation topics'},
    ]

    for topic_data in topics_data:
        ConsultationTopic.objects.get_or_create(
            name=topic_data['name'],
            defaults={'description': topic_data['description']}
        )
    print("Consultation topics seeded successfully!")


def seed_astrologer():
    # Create a user for the astrologer
    user, created = CustomUser.objects.get_or_create(
        email='astrologer@example.com',
        defaults={
            'first_name': 'Acharya',
            'last_name': 'Sharma',
            'phone': '+919876543210',
            'is_staff': True
        }
    )
    if created:
        user.set_password('password123')
        user.save()

    # Create the astrologer
    astrologer, created = Astrologer.objects.get_or_create(
        user=user,
        defaults={
            'name': 'Acharya Sharma',
            'bio': 'Expert Vedic astrologer with 15 years of experience',
            'experience_years': 15,
            'consultation_types': 'speak_now',
            'price_per_minute': 10.00,
            'rating': 4.0,
            'total_reviews': 100,
            'is_available': True
        }
    )

    if created:
        print(f"Astrologer created: {astrologer.name}")
    else:
        print(f"Astrologer already exists: {astrologer.name}")

    return astrologer


def seed_time_slots():
    # Get or create the astrologer
    astrologer = seed_astrologer()

    if not astrologer:
        print("No astrologer found. Please create an astrologer first.")
        return

    # Generate time slots for the next 7 days
    today = datetime.now().date()

    for day_offset in range(7):
        date = today + timedelta(days=day_offset)

        # Morning slots (9 AM - 12 PM)
        for hour in range(9, 12):
            TimeSlot.objects.get_or_create(
                astrologer=astrologer,
                date=date,
                time=datetime.strptime(f"{hour}:00", "%H:%M").time(),
                defaults={'period': 'morning'}
            )

        # Afternoon slots (1 PM - 5 PM)
        for hour in range(13, 17):
            TimeSlot.objects.get_or_create(
                astrologer=astrologer,
                date=date,
                time=datetime.strptime(f"{hour}:00", "%H:%M").time(),
                defaults={'period': 'afternoon'}
            )

        # Evening slots (6 PM - 9 PM)
        for hour in range(18, 21):
            TimeSlot.objects.get_or_create(
                astrologer=astrologer,
                date=date,
                time=datetime.strptime(f"{hour}:00", "%H:%M").time(),
                defaults={'period': 'evening'}
            )

    print(f"Time slots seeded successfully for astrologer {astrologer.name}!")


if __name__ == '__main__':
    seed_languages()
    seed_consultation_topics()
    seed_time_slots()
    print("Seed data completed!")
